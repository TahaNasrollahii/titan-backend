from django.utils.translation import gettext_lazy as _

from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from apps.catalog.models import Game
from apps.core.serializers import ImageUrlField
from apps.core.utils import normalize_digits, normalize_phone

from .models import Badge, Friendship, GameAccount, RankTier, User
from .ranks import tier_for_points


# ------------------------------------------------------------------ reference data
class RankTierSerializer(serializers.ModelSerializer):
    class Meta:
        model = RankTier
        fields = ["slug", "name", "description", "min_points", "color_from", "color_to", "glow", "ornament"]


class BadgeSerializer(serializers.ModelSerializer):
    class Meta:
        model = Badge
        fields = ["slug", "name", "description", "icon"]


class GameRefSerializer(serializers.ModelSerializer):
    class Meta:
        model = Game
        fields = ["slug", "title", "title_en"]


class RankFieldMixin(serializers.Serializer):
    rank = serializers.SerializerMethodField()

    @extend_schema_field(RankTierSerializer(allow_null=True))
    def get_rank(self, user: User):
        tier = tier_for_points(user.points)
        return RankTierSerializer(tier).data if tier else None


# ------------------------------------------------------------------ users
class UserMiniSerializer(serializers.ModelSerializer):
    """Compact public representation used inside other resources (members, reviews, brackets)."""

    avatar = ImageUrlField()
    rank = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ["id", "username", "display_name", "avatar", "avatar_seed", "level", "points", "rank"]

    @extend_schema_field(serializers.CharField(allow_null=True))
    def get_rank(self, user: User) -> str | None:
        tier = tier_for_points(user.points)
        return tier.slug if tier else None


class PresenceUserSerializer(UserMiniSerializer):
    presence = serializers.CharField(read_only=True)
    current_game = GameRefSerializer(read_only=True)

    class Meta(UserMiniSerializer.Meta):
        fields = [*UserMiniSerializer.Meta.fields, "presence", "current_game"]


class PublicPlayerSerializer(RankFieldMixin, serializers.ModelSerializer):
    avatar = ImageUrlField()
    favorite_game = GameRefSerializer(read_only=True)
    badges = serializers.SerializerMethodField()
    max_xp = serializers.IntegerField(read_only=True)
    presence = serializers.CharField(read_only=True)

    class Meta:
        model = User
        fields = [
            "id",
            "username",
            "display_name",
            "avatar",
            "avatar_seed",
            "level",
            "xp",
            "max_xp",
            "points",
            "rank",
            "favorite_game",
            "badges",
            "presence",
            "date_joined",
        ]

    @extend_schema_field(BadgeSerializer(many=True))
    def get_badges(self, user: User):
        return BadgeSerializer([award.badge for award in user.user_badges.all()], many=True).data


class MeSerializer(PublicPlayerSerializer):
    favorite_game = serializers.SlugRelatedField(
        slug_field="slug", queryset=Game.objects.all(), allow_null=True, required=False
    )
    favorite_game_detail = GameRefSerializer(source="favorite_game", read_only=True)

    class Meta(PublicPlayerSerializer.Meta):
        fields = [
            *PublicPlayerSerializer.Meta.fields,
            "phone",
            "full_name",
            "email",
            "favorite_game_detail",
            "is_staff",
        ]
        read_only_fields = [
            "id",
            "phone",
            "avatar",
            "level",
            "xp",
            "points",
            "date_joined",
            "is_staff",
        ]
        extra_kwargs = {"username": {"required": False, "allow_null": False}}

    def validate_username(self, value: str) -> str:
        queryset = User.objects.filter(username__iexact=value).exclude(pk=self.instance.pk)
        if queryset.exists():
            raise serializers.ValidationError(_("This game ID is already taken."), code="username_taken")
        return value


from apps.core.images import validate_and_sanitize_image


class AvatarSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["avatar"]
        extra_kwargs = {"avatar": {"required": True, "allow_null": False}}

    def validate_avatar(self, value):
        return validate_and_sanitize_image(value)


# ------------------------------------------------------------------ auth
class PhoneSerializer(serializers.Serializer):
    phone = serializers.CharField(max_length=20)
    turnstile_token = serializers.CharField(required=False, allow_blank=True, write_only=True)

    def validate_phone(self, value: str) -> str:
        return normalize_phone(value)


class OTPVerifySerializer(PhoneSerializer):
    code = serializers.CharField(max_length=10)

    def validate_code(self, value: str) -> str:
        from django.conf import settings
        digits = normalize_digits(value).strip()
        if len(digits) != settings.OTP_LENGTH:
            raise serializers.ValidationError(_("Verification code must be exactly %(len)d digits.") % {"len": settings.OTP_LENGTH})
        return digits


class OTPRequestResponseSerializer(serializers.Serializer):
    phone = serializers.CharField()
    expires_in = serializers.IntegerField()
    resend_in = serializers.IntegerField()


class AuthTokensSerializer(serializers.Serializer):
    access = serializers.CharField()
    refresh = serializers.CharField()
    is_new_user = serializers.BooleanField()
    user = MeSerializer()


class RefreshTokenSerializer(serializers.Serializer):
    refresh = serializers.CharField()


class HeartbeatSerializer(serializers.Serializer):
    status = serializers.ChoiceField(
        choices=[User.Presence.ONLINE, User.Presence.AWAY, User.Presence.IN_GAME],
        default=User.Presence.ONLINE,
    )
    game = serializers.SlugRelatedField(
        slug_field="slug", queryset=Game.objects.all(), required=False, allow_null=True
    )


# ------------------------------------------------------------------ game accounts
CATEGORY_DEFAULT_GAMES = {
    GameAccount.Category.EPIC_GAMES: "fortnite",
    GameAccount.Category.ACTIVISION: "call-of-duty",
    GameAccount.Category.RIOT_GAMES: "valorant",
    GameAccount.Category.SUPERCELL: "clash-of-clans",
    GameAccount.Category.PLAYER_ID: "pubg",
}


def infer_account_category(
    *,
    credential_type: str = "",
    game: Game | None = None,
    title: str = "",
) -> str:
    lower_title = (title or "").lower()
    if (
        credential_type == "supercell_id"
        or (game is not None and (game.slug == "clash-of-clans" or game.credential_type == "supercell_id"))
        or "سوپرسل" in title
        or "supercell" in lower_title
    ):
        return GameAccount.Category.SUPERCELL
    if credential_type == "player_id" or (
        game is not None and (game.slug == "pubg" or game.credential_type == "player_id")
    ):
        return GameAccount.Category.PLAYER_ID
    if any(token in lower_title for token in ("psn", "playstation")) or any(
        token in title for token in ("پلی‌استیشن", "پلی استیشن")
    ):
        return GameAccount.Category.PSN
    if "xbox" in lower_title or "ایکس‌باکس" in title or "ایکس باکس" in title:
        return GameAccount.Category.XBOX
    if game is not None and game.slug == "fortnite":
        return GameAccount.Category.EPIC_GAMES
    if game is not None and game.slug == "call-of-duty":
        return GameAccount.Category.ACTIVISION
    if game is not None and game.slug == "valorant":
        return GameAccount.Category.RIOT_GAMES
    return GameAccount.Category.OTHER


class GameAccountSerializer(serializers.ModelSerializer):
    category = serializers.ChoiceField(choices=GameAccount.Category.choices, required=False)
    category_display = serializers.CharField(source="get_category_display", read_only=True)
    password = serializers.CharField(
        write_only=True, required=False, allow_blank=True, style={"input_type": "password"}, max_length=256
    )
    backup_code = serializers.CharField(
        write_only=True, required=False, allow_blank=True, style={"input_type": "password"}, max_length=128
    )
    clear_backup_code = serializers.BooleanField(write_only=True, required=False, default=False)
    two_factor_disabled = serializers.BooleanField(required=False)
    credential_type = serializers.CharField(write_only=True, required=False, allow_blank=True)
    has_password = serializers.SerializerMethodField()
    has_backup_code = serializers.SerializerMethodField()
    game = serializers.SlugRelatedField(
        slug_field="slug", queryset=Game.objects.all(), required=False, allow_null=True
    )

    class Meta:
        model = GameAccount
        fields = [
            "id",
            "category",
            "category_display",
            "title",
            "username",
            "password",
            "backup_code",
            "clear_backup_code",
            "two_factor_disabled",
            "credential_type",
            "has_password",
            "has_backup_code",
            "game",
            "created_at",
        ]
        read_only_fields = ["id", "category_display", "created_at"]

    def get_has_password(self, account: GameAccount) -> bool:
        return bool(account.password)

    def get_has_backup_code(self, account: GameAccount) -> bool:
        return bool(account.backup_code)

    def validate(self, attrs):
        credential_type = attrs.pop("credential_type", "")
        clear_backup = attrs.pop("clear_backup_code", False)
        explicit_category = bool(self.initial_data.get("category")) if hasattr(self, "initial_data") else False

        game = attrs.get("game", self.instance.game if self.instance else None)
        title = attrs.get("title", self.instance.title if self.instance else "")

        if attrs.get("category"):
            category = attrs["category"]
        elif self.instance is not None:
            category = self.instance.category
        else:
            category = infer_account_category(credential_type=credential_type, game=game, title=title)
        attrs["category"] = category

        is_id_only = category in GameAccount.ID_ONLY_CATEGORIES or credential_type in ("supercell_id", "player_id")
        if is_id_only:
            attrs["password"] = ""
        else:
            if self.instance is None and not attrs.get("password"):
                raise serializers.ValidationError({"password": _("This field is required.")})
            if self.instance is not None and not attrs.get("password"):
                if not self.instance.password:
                    raise serializers.ValidationError(
                        {"password": _("وارد کردن رمز عبور برای این دسته‌بندی اکانت الزامی است.")}
                    )
                attrs.pop("password", None)  # blank on update means "keep the current password"

        # Epic Games & Xbox require explicit confirmation that 2FA is turned off when category is selected.
        if explicit_category and category in GameAccount.TWO_FACTOR_OFF_CATEGORIES:
            two_fa_confirmed = (
                attrs.get("two_factor_disabled")
                if "two_factor_disabled" in attrs
                else (
                    self.instance.two_factor_disabled
                    if (self.instance is not None and self.instance.category == category)
                    else False
                )
            )
            if not two_fa_confirmed:
                raise serializers.ValidationError(
                    {
                        "two_factor_disabled": _(
                            "لطفاً خاموش بودن تایید دومرحله‌ای (2FA) این اکانت را تایید کنید."
                        )
                    }
                )

        # PSN backup code is optional when saving in profile (mandatory at checkout), encrypted at rest.
        raw_backup = attrs.get("backup_code")
        if category in GameAccount.BACKUP_CODE_CATEGORIES:
            if clear_backup:
                attrs["backup_code"] = ""
            elif raw_backup is not None and raw_backup.strip():
                attrs["backup_code"] = raw_backup.strip()
            elif self.instance is not None:
                attrs.pop("backup_code", None)  # blank on update keeps existing saved backup code
            else:
                attrs["backup_code"] = ""
        else:
            if self.instance is None or clear_backup:
                attrs["backup_code"] = ""
            else:
                attrs.pop("backup_code", None)

        # Auto-associate default game on creation if none was supplied.
        if self.instance is None and not attrs.get("game") and category in CATEGORY_DEFAULT_GAMES:
            default_game = Game.objects.filter(slug=CATEGORY_DEFAULT_GAMES[category]).first()
            if default_game is not None:
                attrs["game"] = default_game

        return attrs


# ------------------------------------------------------------------ friends
class FriendRequestSerializer(serializers.ModelSerializer):
    from_user = UserMiniSerializer(read_only=True)
    to_user = UserMiniSerializer(read_only=True)

    class Meta:
        model = Friendship
        fields = ["id", "from_user", "to_user", "status", "created_at"]


class AddFriendSerializer(serializers.Serializer):
    username = serializers.CharField(max_length=32)

    def validate_username(self, value: str) -> User:
        user = User.objects.filter(username__iexact=value, is_active=True).first()
        if user is None:
            raise serializers.ValidationError(_("No player with this game ID was found."), code="not_found")
        return user

# ba_meta require api 9

"""Isolated, local-only creative sandbox for BombSquad 1.8.0a43.

This plugin deliberately leaves real currency, Gold Pass, purchase records,
and cloud data alone. It keeps the isolated sandbox profile signed out and
changes local content-availability queries only while launched through the
matching Creative Sandbox launcher.
"""

from __future__ import annotations

from dataclasses import dataclass
import os
from typing import Any, Callable, override

import bacommon.classic
import bacommon.cloud
import bacommon.docui.v1 as dui1
import _baclassic
import babase
import bascenev1 as bs
import bauiv1 as bui
from bauiv1 import builtinassets
from baclassic._accountv1 import AccountV1Subsystem
from baclassic._appsubsystem import ClassicAppSubsystem
from baclassic._store import StoreSubsystem
from bascenev1._lobby import Chooser
from bascenev1lib.actor import spazappearance
from bauiv1lib import gettokens as gettokens_ui
from bauiv1lib.characterpicker import CharacterPicker
from bauiv1lib.coop.browser import CoopBrowserWindow
from bauiv1lib.iconpicker import IconPicker
from bauiv1lib.inventory import InventoryUIController
from bauiv1lib.mainmenu import MainMenuWindow
from bauiv1lib.play import PlayWindow
from bauiv1lib.playlist.addgame import PlaylistAddGameWindow
from bauiv1lib.playlist.mapselect import PlaylistMapSelectWindow
from bauiv1lib.profile.edit import EditProfileWindow


_ENV_MARKER = 'BOMBSQUAD_CREATIVE_SANDBOX'
_CONFIG_MARKER = 'Creative Sandbox Profile'
_WALLET_CONFIG_KEY = 'Creative Sandbox Local Wallet'
_MAX_LOCAL_BALANCE = 99_999_999
_TOKEN_PACKS = {
    'tokens1': bacommon.classic.TOKENS1_COUNT,
    'tokens2': bacommon.classic.TOKENS2_COUNT,
    'tokens3': bacommon.classic.TOKENS3_COUNT,
    'tokens4': bacommon.classic.TOKENS4_COUNT,
}
_CHARACTER_PURCHASES = {
    'characters.santa': 'Santa Claus',
    'characters.frosty': 'Frosty',
    'characters.bones': 'Bones',
    'characters.bernard': 'Bernard',
    'characters.pixie': 'Pixel',
    'characters.pascal': 'Pascal',
    'characters.actionhero': 'Todd McBurton',
    'characters.taobaomascot': 'Taobao Mascot',
    'characters.agent': 'Agent Johnson',
    'characters.jumpsuit': 'Lee',
    'characters.assassin': 'Zola',
    'characters.wizard': 'Grumbledorf',
    'characters.cowboy': 'Butch',
    'characters.witch': 'Witch',
    'characters.warrior': 'Warrior',
    'characters.superhero': 'Middle-Man',
    'characters.alien': 'Alien',
    'characters.oldlady': 'OldLady',
    'characters.gladiator': 'Gladiator',
    'characters.wrestler': 'Wrestler',
    'characters.operasinger': 'Gretel',
    'characters.robot': 'Robot',
    'characters.cyborg': 'B-9000',
    'characters.bunny': 'Easter Bunny',
    'characters.kronk': 'Kronk',
    'characters.zoe': 'Zoe',
    'characters.jackmorgan': 'Jack Morgan',
    'characters.mel': 'Mel',
    'characters.snakeshadow': 'Snake Shadow',
}
_LOCAL_GAMES = (
    'games.race',
    'games.ninja_fight',
    'games.meteor_shower',
    'games.target_practice',
    'games.easter_egg_hunt',
)
_LOCAL_UPGRADES = (
    'upgrades.infinite_onslaught',
    'upgrades.infinite_runaround',
)
_LOCAL_MAPS = ('maps.lake_frigid',)
_EASTER_CHALLENGES = (
    'Challenges:Easter Egg Hunt',
    'Challenges:Pro Easter Egg Hunt',
)
_CATEGORY_ORDER = ('characters', 'icons', 'minigames', 'upgrades', 'maps')
_CATEGORY_LABELS = {
    'characters': 'Characters',
    'icons': 'Icons',
    'minigames': 'Minigames',
    'upgrades': 'Infinite Modes',
    'maps': 'Maps',
}
_GAME_REQUIREMENTS = {
    'Challenges:Infinite Runaround': ('upgrades.infinite_runaround',),
    'Challenges:Tournament Infinite Runaround': (
        'upgrades.infinite_runaround',
    ),
    'Challenges:Infinite Onslaught': ('upgrades.infinite_onslaught',),
    'Challenges:Tournament Infinite Onslaught': (
        'upgrades.infinite_onslaught',
    ),
    'Challenges:Meteor Shower': ('games.meteor_shower',),
    'Challenges:Epic Meteor Shower': ('games.meteor_shower',),
    'Challenges:Target Practice': ('games.target_practice',),
    'Challenges:Target Practice B': ('games.target_practice',),
    'Challenges:Ninja Fight': ('games.ninja_fight',),
    'Challenges:Pro Ninja Fight': ('games.ninja_fight',),
    'Challenges:Race': ('games.race',),
    'Challenges:Pro Race': ('games.race',),
    'Challenges:Lake Frigid Race': ('games.race', 'maps.lake_frigid'),
    'Challenges:Easter Egg Hunt': ('games.easter_egg_hunt',),
    'Challenges:Pro Easter Egg Hunt': ('games.easter_egg_hunt',),
}
_PATCHED = False
_original_root_account_call: Any = None
_original_root_achievements_call: Any = None
_original_root_get_tokens_call: Any = None
_original_root_store_call: Any = None
_sandbox_added_coop_entries: set[str] = set()

_original_get_appearances = spazappearance.get_appearances
_original_get_unowned_maps = StoreSubsystem.get_unowned_maps
_original_get_unowned_game_types = StoreSubsystem.get_unowned_game_types
_original_required_purchases_for_game = (
    ClassicAppSubsystem.required_purchases_for_game
)
_original_get_purchased_icons = AccountV1Subsystem.get_purchased_icons
_original_get_player_profile_icon = bs.get_player_profile_icon
_original_chooser_getname = Chooser._getname
_original_connect_to_party = bs.connect_to_party
_original_set_public_party_enabled = bs.set_public_party_enabled
_original_main_menu_gather_press = MainMenuWindow._gather_press
_original_play_coop = PlayWindow._coop
_original_coop_update = CoopBrowserWindow._update
_original_coop_run_tournament = CoopBrowserWindow.run_tournament
_original_coop_run_game_public = CoopBrowserWindow.run_game
_original_get_tokens_window = gettokens_ui.GetTokensWindow
_original_coop_run_game = CoopBrowserWindow._run_game
_original_inventory_fulfill_request = InventoryUIController.fulfill_request
_original_character_picker_store_press = CharacterPicker._on_store_press
_original_icon_picker_store_press = IconPicker._on_store_press
_original_edit_profile_init = EditProfileWindow.__init__
_original_edit_profile_icon_pick = EditProfileWindow.on_icon_picker_pick
_original_edit_profile_icon_get_more = (
    EditProfileWindow.on_icon_picker_get_more_press
)
_original_edit_profile_character_get_more = (
    EditProfileWindow.on_character_picker_get_more_press
)
_original_edit_profile_local_info = EditProfileWindow.show_local_profile_info
_original_map_select_store_press = PlaylistMapSelectWindow._on_store_press
_original_add_game_get_more_press = (
    PlaylistAddGameWindow._on_get_more_games_press
)


@dataclass(frozen=True)
class _LocalStoreOffer:
    itemid: str
    category: str
    token_cost: int
    ticket_cost: int
    appearance: str | None = None


def _is_sandbox_launch() -> bool:
    """Return whether both launcher and isolated config identify sandbox."""
    return (
        os.environ.get(_ENV_MARKER) == '1'
        and babase.app.config.get(_CONFIG_MARKER) is True
    )


def _unlocks_are_active() -> bool:
    """Unlocks are active for any profile launched through the sandbox."""
    return _is_sandbox_launch()


def _show_online_blocked() -> None:
    babase.screenmessage(
        'Creative Sandbox is local-only. Exit it and launch normal BombSquad'
        ' to play online.',
        color=(1.0, 0.35, 0.2),
    )


def _force_sandbox_signed_out() -> None:
    """Keep account credentials out of the isolated sandbox profile."""
    if not _is_sandbox_launch():
        return
    plus = babase.app.plus
    if plus is None:
        return
    if plus.accounts.have_primary_credentials():
        plus.accounts.set_primary_credentials(None)
    if plus.get_v1_account_state() in ('signed_in', 'signing_in'):
        plus.sign_out_v1()
    config = babase.app.config
    if config.get('Auto Account State') != 'signed_out':
        config['Auto Account State'] = 'signed_out'
        config.commit()


def _get_local_store_offers() -> dict[str, _LocalStoreOffer]:
    """Build the deterministic local catalog from installed game assets."""
    classic = babase.app.classic
    if classic is None:
        return {}

    store_items = classic.store.get_store_items()
    offers: dict[str, _LocalStoreOffer] = {}

    for itemid, appearance in _CHARACTER_PURCHASES.items():
        if appearance in classic.spaz_appearances:
            offers[itemid] = _LocalStoreOffer(
                itemid, 'characters', 400, 2500, appearance
            )

    for itemid, item in store_items.items():
        if itemid.startswith('icons.') and isinstance(item.get('icon'), str):
            offers[itemid] = _LocalStoreOffer(
                itemid, 'icons', 50, 300
            )

    for itemid in _LOCAL_GAMES:
        if itemid in store_items:
            offers[itemid] = _LocalStoreOffer(
                itemid, 'minigames', 250, 1500
            )
    for itemid in _LOCAL_UPGRADES:
        if itemid in store_items:
            offers[itemid] = _LocalStoreOffer(
                itemid, 'upgrades', 500, 3000
            )
    for itemid in _LOCAL_MAPS:
        if itemid in store_items:
            offers[itemid] = _LocalStoreOffer(itemid, 'maps', 300, 1800)

    return offers


def _clean_local_balance(value: Any) -> int:
    try:
        value_int = int(value)
    except (OverflowError, TypeError, ValueError):
        return 0
    return max(0, min(_MAX_LOCAL_BALANCE, value_int))


def _read_local_state() -> tuple[int, int, bool, set[str]]:
    """Read and sanitize the sandbox wallet and local ownership ledger."""
    raw = babase.app.config.get(_WALLET_CONFIG_KEY, {})
    if not isinstance(raw, dict):
        raw = {}

    raw_owned = raw.get('owned_items', [])
    if not isinstance(raw_owned, (list, tuple, set, frozenset)):
        raw_owned = []
    allowed = set(_get_local_store_offers())
    owned = {
        itemid
        for itemid in raw_owned
        if isinstance(itemid, str) and itemid in allowed
    }
    return (
        _clean_local_balance(raw.get('tokens', 0)),
        _clean_local_balance(raw.get('tickets', 0)),
        raw.get('gold_pass') is True,
        owned,
    )


def _read_local_wallet() -> tuple[int, int, bool]:
    tokens, tickets, gold_pass, _owned = _read_local_state()
    return tokens, tickets, gold_pass


def _sync_root_wallet_display() -> bool:
    """Mirror local balances to signed-out native meters when ready."""
    if not _is_sandbox_launch():
        return False

    classic = bui.app.classic
    plus = bui.app.plus
    if (
        classic is None
        or plus is None
        or plus.accounts.primary is not None
    ):
        # A signed-in account keeps ownership of the native cloud meters.
        return False

    tokens, tickets, _gold_pass = _read_local_wallet()
    classic.tokens = tokens
    classic.tickets = tickets

    # This is the same native display setter Classic mode uses. Everything
    # except the two local balances stays in its signed-out/empty state, so
    # this cannot create account data, purchases, or cloud transactions.
    try:
        _baclassic.set_root_ui_account_values(
            tickets=tickets,
            tokens=tokens,
            league_type='',
            league_number=-1,
            league_rank=-1,
            achievements_percent_text='',
            level_text='',
            xp_text='',
            inbox_count=-1,
            inbox_count_is_max=False,
            inbox_announce_text='',
            gold_pass=False,
            chest_0_appearance='',
            chest_1_appearance='',
            chest_2_appearance='',
            chest_3_appearance='',
            chest_0_create_time=-1.0,
            chest_1_create_time=-1.0,
            chest_2_create_time=-1.0,
            chest_3_create_time=-1.0,
            chest_0_unlock_time=-1.0,
            chest_1_unlock_time=-1.0,
            chest_2_unlock_time=-1.0,
            chest_3_unlock_time=-1.0,
            chest_0_unlock_tokens=-1,
            chest_1_unlock_tokens=-1,
            chest_2_unlock_tokens=-1,
            chest_3_unlock_tokens=-1,
            chest_0_ad_allow_time=-1.0,
            chest_1_ad_allow_time=-1.0,
            chest_2_ad_allow_time=-1.0,
            chest_3_ad_allow_time=-1.0,
            store_style='',
        )
        _baclassic.set_have_live_account_values(True)
    except RuntimeError:
        # Plugin startup can run just before ClassicAppMode becomes active.
        # The existing root timer retries this once per second.
        return False
    return True


def _read_local_purchases() -> set[str]:
    return _read_local_state()[3]


def _write_local_state(
    tokens: int,
    tickets: int,
    gold_pass: bool,
    owned_items: set[str],
) -> None:
    """Atomically persist one namespaced local wallet/ownership snapshot."""
    allowed = set(_get_local_store_offers())
    babase.app.config[_WALLET_CONFIG_KEY] = {
        'version': 2,
        'tokens': _clean_local_balance(tokens),
        'tickets': _clean_local_balance(tickets),
        'gold_pass': bool(gold_pass),
        'owned_items': sorted(owned_items & allowed),
    }
    babase.app.config.commit()
    _sync_root_wallet_display()


def _write_local_wallet(tokens: int, tickets: int, gold_pass: bool) -> None:
    """Update balances without losing locally purchased items."""
    _write_local_state(
        tokens, tickets, gold_pass, _read_local_purchases()
    )


def _buy_local_item(itemid: str, currency: str) -> tuple[bool, str]:
    """Buy one whitelisted local item without touching account state."""
    if not _is_sandbox_launch():
        return False, 'Local purchase refused outside Creative Sandbox.'

    offer = _get_local_store_offers().get(itemid)
    if offer is None:
        return False, 'That item is not part of the local sandbox catalog.'
    if currency not in {'tokens', 'tickets'}:
        return False, 'Unknown local currency.'

    tokens, tickets, gold_pass, owned = _read_local_state()
    if itemid in owned:
        return False, 'This item is already owned locally.'

    price = offer.token_cost if currency == 'tokens' else offer.ticket_cost
    if price <= 0:
        return False, 'Invalid local price.'

    if not gold_pass:
        if currency == 'tokens':
            if tokens < price:
                return False, 'Not enough local sandbox tokens.'
            tokens -= price
        else:
            if tickets < price:
                return False, 'Not enough local sandbox tickets.'
            tickets -= price

    owned.add(itemid)
    _write_local_state(tokens, tickets, gold_pass, owned)
    _sync_local_coop_visibility()
    return True, 'Purchased locally. It is now available in this sandbox.'


def _local_item_name(offer: _LocalStoreOffer) -> str | bui.Lstr:
    if offer.appearance is not None:
        return bui.Lstr(translate=('characterNames', offer.appearance))
    if offer.itemid.startswith('icons.'):
        return offer.itemid.split('.', 1)[1].replace('_', ' ').title()
    classic = babase.app.classic
    if classic is None:
        return offer.itemid
    return classic.store.get_store_item_name_translated(offer.itemid)


def _evaluated_local_item_name(offer: _LocalStoreOffer) -> str:
    name = _local_item_name(offer)
    return name.evaluate() if isinstance(name, bui.Lstr) else str(name)


def _local_inventory_text_button(
    label: str, widget_id: str
) -> dui1.Button:
    return dui1.Button(
        label=label,
        size=(190, 74),
        color=(0.32, 0.27, 0.42, 1.0),
        label_color=(0.9, 0.9, 1.0, 1.0),
        label_scale=0.65,
        widget_id=widget_id,
    )


def _local_inventory_placeholder(category: str) -> dui1.Button:
    return dui1.Button(
        label=f'No local {category} owned yet.',
        size=(250, 70),
        color=(1.0, 1.0, 1.0, 0.0),
        label_color=(0.7, 0.7, 0.75, 0.8),
        label_scale=0.65,
        widget_id=f'empty.{category}',
    )


def _get_local_inventory_rows() -> list[dui1.ButtonRow]:
    """Build an offline inventory strictly from sandbox-local state."""
    classic = babase.app.classic
    if classic is None:
        return []

    tokens, tickets, gold_pass, owned = _read_local_state()
    offers = _get_local_store_offers()
    wallet_text = (
        'Tokens: INFINITE  |  Tickets: INFINITE'
        if gold_pass
        else f'Tokens: {tokens:,}  |  Tickets: {tickets:,}'
    )
    rows: list[dui1.ButtonRow] = [
        dui1.ButtonRow(
            center_content=True,
            buttons=[
                dui1.Button(
                    label=f'CREATIVE SANDBOX LOCAL INVENTORY  |  {wallet_text}',
                    size=(690, 64),
                    color=(1.0, 1.0, 1.0, 0.0),
                    label_color=(0.25, 0.95, 1.0, 1.0),
                    label_scale=0.65,
                    widget_id='sandbox.local.inventory.info',
                )
            ],
        )
    ]

    white_texture = f'{builtinassets.__asset_package__}:textures/white'
    icon_mask = (
        f'{builtinassets.__asset_package__}:textures/character_icon_mask'
    )
    character_buttons: list[dui1.Button] = []
    character_names = spazappearance.get_appearances(include_locked=False)
    character_names.sort(
        key=lambda name: bui.Lstr(
            translate=('characterNames', name)
        ).evaluate().lower()
    )
    for character_name in character_names:
        appearance = classic.spaz_appearances.get(character_name)
        if appearance is None:
            continue
        display_name = bui.Lstr(
            translate=('characterNames', character_name)
        ).evaluate()
        character_buttons.append(
            dui1.Button(
                texture=white_texture,
                size=(145, 175),
                action=dui1.Local(
                    default_sound=False,
                    immediate_local_action='spawn_bot',
                    immediate_local_action_args={
                        'name': f'"{character_name}"'
                    },
                ),
                color=(1.0, 1.0, 1.0, 0.0),
                widget_id=f'local.character.{character_name}',
                decorations=[
                    dui1.Image(
                        appearance.icon_texture,
                        position=(0, 15),
                        size=(140, 140),
                        mask_texture=icon_mask,
                        tint_texture=appearance.icon_mask_texture,
                        tint_color=(
                            appearance.default_color
                            if appearance.default_color is not None
                            else (0.6, 0.6, 0.6)
                        ),
                        tint2_color=(
                            appearance.default_highlight
                            if appearance.default_highlight is not None
                            else (0.2, 1.0, 0.2)
                        ),
                    ),
                    dui1.Text(
                        display_name,
                        position=(0, -75),
                        size=(130, 40),
                        flatness=1.0,
                        shadow=1.0,
                        color=(0.9, 0.9, 1.0, 1.0),
                    ),
                ],
            )
        )
    rows.append(
        dui1.ButtonRow(
            title='Your Local Characters',
            subtitle='Click a character to preview it on the main menu.',
            buttons=character_buttons
            or [_local_inventory_placeholder('characters')],
        )
    )

    icon_buttons: list[dui1.Button] = []
    for itemid in sorted(item for item in owned if item.startswith('icons.')):
        item = classic.store.get_store_items().get(itemid, {})
        icon = item.get('icon')
        offer = offers.get(itemid)
        if not isinstance(icon, str) or offer is None:
            continue
        icon_buttons.append(
            _local_inventory_text_button(
                f'{icon}  {_evaluated_local_item_name(offer)}',
                f'local.{itemid}',
            )
        )
    rows.append(
        dui1.ButtonRow(
            title='Your Local Icons',
            buttons=icon_buttons or [_local_inventory_placeholder('icons')],
        )
    )

    item_buttons: list[dui1.Button] = []
    if gold_pass:
        item_buttons.append(
            _local_inventory_text_button(
                'Local Gold Pass\nUnlimited sandbox spending',
                'local.gold_pass',
            )
        )
    for itemid in sorted(item for item in owned if item.startswith('upgrades.')):
        offer = offers.get(itemid)
        if offer is not None:
            item_buttons.append(
                _local_inventory_text_button(
                    _evaluated_local_item_name(offer), f'local.{itemid}'
                )
            )
    rows.append(
        dui1.ButtonRow(
            title='Your Local Items',
            buttons=item_buttons or [_local_inventory_placeholder('items')],
        )
    )

    for title, prefix, empty_name in (
        ('Your Local Maps', 'maps.', 'maps'),
        ('Your Local Minigames', 'games.', 'minigames'),
    ):
        buttons: list[dui1.Button] = []
        for itemid in sorted(item for item in owned if item.startswith(prefix)):
            offer = offers.get(itemid)
            if offer is not None:
                buttons.append(
                    _local_inventory_text_button(
                        _evaluated_local_item_name(offer), f'local.{itemid}'
                    )
                )
        rows.append(
            dui1.ButtonRow(
                title=title,
                buttons=buttons or [_local_inventory_placeholder(empty_name)],
            )
        )
    return rows


def _sandbox_inventory_fulfill_request(
    self: InventoryUIController, request: Any
) -> Any:
    """Return profiles plus local ownership without any cloud request."""
    if not _is_sandbox_launch() or self._player_profiles_only:
        return _original_inventory_fulfill_request(self, request)

    self._player_profiles_only = True
    try:
        response = _original_inventory_fulfill_request(self, request)
    finally:
        self._player_profiles_only = False

    if (
        isinstance(request, dui1.Request)
        and request.path == '/'
        and isinstance(response, dui1.Response)
    ):
        response.page.rows.extend(_get_local_inventory_rows())
    return response


def _sync_local_coop_visibility() -> None:
    """Expose locally owned seasonal games without faking cloud purchases."""
    if not _is_sandbox_launch():
        return
    classic = babase.app.classic
    plus = babase.app.plus
    if classic is None or plus is None:
        return

    current = classic.custom_coop_practice_games
    owned = _read_local_purchases()
    stock_easter_visible = bool(
        plus.get_v1_account_misc_read_val('easter', False)
        or 'games.easter_egg_hunt' in classic.purchases
    )
    desired = (
        set(_EASTER_CHALLENGES)
        if 'games.easter_egg_hunt' in owned and not stock_easter_visible
        else set()
    )

    for game in tuple(_sandbox_added_coop_entries):
        if game not in desired:
            if game in current:
                current.remove(game)
            _sandbox_added_coop_entries.discard(game)
    for game in desired:
        if game not in current:
            current.append(game)
            _sandbox_added_coop_entries.add(game)


def _remove_local_coop_visibility() -> None:
    classic = babase.app.classic
    if classic is not None:
        current = classic.custom_coop_practice_games
        for game in tuple(_sandbox_added_coop_entries):
            if game in current:
                current.remove(game)
    _sandbox_added_coop_entries.clear()


def _sandbox_get_appearances(
    include_locked: bool = False,
    purchases: Any = None,
) -> list[str]:
    # A None purchase list represents this local player. Explicit containers
    # remain authoritative for remote players and are preserved unchanged.
    if _unlocks_are_active() and purchases is None:
        purchases = _read_local_purchases()
    return _original_get_appearances(include_locked, purchases)


def _sandbox_get_unowned_maps(self: StoreSubsystem) -> list[str]:
    if _unlocks_are_active():
        owned = _read_local_purchases()
        return sorted(
            self.get_store_item(offer.itemid)['map_type'].name
            for offer in _get_local_store_offers().values()
            if offer.category == 'maps' and offer.itemid not in owned
        )
    return _original_get_unowned_maps(self)


def _sandbox_get_unowned_game_types(
    self: StoreSubsystem,
) -> set[type[bs.GameActivity]]:
    if _unlocks_are_active():
        owned = _read_local_purchases()
        return {
            self.get_store_item(offer.itemid)['gametype']
            for offer in _get_local_store_offers().values()
            if offer.category == 'minigames' and offer.itemid not in owned
        }
    return _original_get_unowned_game_types(self)


def _sandbox_required_purchases_for_game(
    self: ClassicAppSubsystem, game: str
) -> list[str]:
    if _unlocks_are_active():
        required = _GAME_REQUIREMENTS.get(game)
        if required is not None:
            owned = _read_local_purchases()
            return [itemid for itemid in required if itemid not in owned]
    return _original_required_purchases_for_game(self, game)


def _sandbox_get_purchased_icons(self: AccountV1Subsystem) -> list[str]:
    if not _unlocks_are_active():
        return _original_get_purchased_icons(self)

    classic = babase.app.classic
    if classic is None:
        return []
    owned = _read_local_purchases()
    return [
        item['icon']
        for item_id, item in classic.store.get_store_items().items()
        if item_id in owned
        and item_id.startswith('icons.')
        and isinstance(item.get('icon'), str)
    ]


def _sandbox_get_player_profile_icon(profilename: str) -> str:
    """Show locally selected icons without making profiles cloud-global."""
    if _is_sandbox_launch():
        profile = babase.app.config.get('Player Profiles', {}).get(
            profilename, {}
        )
        if isinstance(profile, dict) and not profile.get('global', False):
            icon = profile.get('icon', '')
            return icon if isinstance(icon, str) else ''
    return _original_get_player_profile_icon(profilename)


def _sandbox_chooser_getname(self: Chooser, full: bool = False) -> str:
    """Prefix full local-player names with their sandbox-selected icon."""
    name = _original_chooser_getname(self, full)
    if not _is_sandbox_launch() or not full:
        return name
    profile_name = self._profilenames[self._profileindex]
    if profile_name in ('_random', '_edit', '__account__'):
        return name
    profile = self._profiles.get(profile_name, {})
    if profile.get('global', False):
        return name
    icon = profile.get('icon', '')
    return f'{icon}{name}' if isinstance(icon, str) and icon else name


def _sandbox_connect_to_party(*args: Any, **kwargs: Any) -> Any:
    if _is_sandbox_launch():
        _show_online_blocked()
        return None
    return _original_connect_to_party(*args, **kwargs)


def _sandbox_set_public_party_enabled(enabled: bool) -> None:
    if _is_sandbox_launch():
        if enabled:
            _show_online_blocked()
        _original_set_public_party_enabled(False)
        return
    _original_set_public_party_enabled(enabled)


def _sandbox_main_menu_gather_press(self: MainMenuWindow) -> None:
    """Keep account-authoritative online play out of this process."""
    if _is_sandbox_launch():
        _show_online_blocked()
        builtinassets.audio.error.get().play()
        return
    _original_main_menu_gather_press(self)


def _sandbox_play_coop(self: PlayWindow) -> None:
    """Open local campaigns and practice without requiring sign-in."""
    if not _is_sandbox_launch():
        _original_play_coop(self)
        return
    if not self.main_window_has_control():
        return
    self.main_window_replace(
        lambda: CoopBrowserWindow(origin_widget=self._coop_button)
    )


def _sandbox_coop_update(self: CoopBrowserWindow) -> None:
    """Update local campaign UI without issuing tournament queries."""
    if not _is_sandbox_launch():
        _original_coop_update(self)
        return
    if not self._root_widget:
        return
    if self._tournament_button_count != 0:
        self._tournament_button_count = 0
        bui.app.config['Tournament Rows'] = 0
        self._refresh()
    self._tourney_data_up_to_date = False
    self._update_hard_mode_lock_image()


def _sandbox_coop_run_tournament(
    self: CoopBrowserWindow, tournament_button: Any
) -> None:
    """Leave official online tournaments disabled in the local sandbox."""
    if _is_sandbox_launch():
        del tournament_button
        _show_online_blocked()
        builtinassets.audio.error.get().play()
        return
    _original_coop_run_tournament(self, tournament_button)


def _sandbox_coop_run_game_public(
    self: CoopBrowserWindow,
    game: str,
    origin_widget: bui.Widget | None = None,
) -> None:
    """Skip online analytics/chest checks for sandbox-local sessions."""
    if _is_sandbox_launch():
        self._run_game(game=game, origin_widget=origin_widget)
        return
    _original_coop_run_game_public(self, game, origin_widget)


def _sandbox_coop_run_game(
    self: CoopBrowserWindow,
    game: str,
    origin_widget: bui.Widget | None = None,
) -> None:
    """Route locked local challenges to the local Store, never sign-in."""
    if not _is_sandbox_launch():
        _original_coop_run_game(self, game, origin_widget)
        return
    classic = babase.app.classic
    if classic is None:
        return
    if game == 'Easy:The Last Stand':
        _original_coop_run_game(self, game, origin_widget)
        return
    missing = classic.required_purchases_for_game(game)
    if missing:
        offer = _get_local_store_offers().get(missing[0])
        category = offer.category if offer is not None else 'minigames'
        bui.screenmessage(
            'Buy the required item in the local sandbox Store.',
            color=(1.0, 0.75, 0.2),
        )
        _show_sandbox_store(origin_widget, category=category)
        return
    self._save_state()
    if classic.launch_coop_game(game, args={'submit_score': False}):
        bui.containerwidget(edit=self._root_widget, transition='out_left')


def _sandbox_character_picker_store_press(self: CharacterPicker) -> None:
    if not _is_sandbox_launch():
        _original_character_picker_store_press(self)
        return
    if self._delegate is not None:
        self._delegate.on_character_picker_get_more_press()
    self._transition_out()


def _sandbox_icon_picker_store_press(self: IconPicker) -> None:
    if not _is_sandbox_launch():
        _original_icon_picker_store_press(self)
        return
    if self._delegate is not None:
        self._delegate.on_icon_picker_get_more_press()
    self._transition_out()


def _sandbox_edit_profile_init(
    self: EditProfileWindow, *args: Any, **kwargs: Any
) -> None:
    _original_edit_profile_init(self, *args, **kwargs)
    if (
        _is_sandbox_launch()
        and not self._is_account_profile
        and not self._global
        and self._upgrade_button is not None
    ):
        # Local profiles already persist an icon field; stock simply hides
        # its picker unless a cloud-global profile is being edited. Reuse the
        # otherwise unavailable Upgrade button as a compact local icon picker.
        self._icon_button = self._upgrade_button
        self._icon_button_label = None
        bui.buttonwidget(
            edit=self._icon_button,
            label=self._icon,
            size=(48, 30),
            text_scale=1.25,
            on_activate_call=self._on_icon_press,
        )


def _sandbox_edit_profile_icon_pick(
    self: EditProfileWindow, icon: str
) -> None:
    _original_edit_profile_icon_pick(self, icon)
    if (
        _is_sandbox_launch()
        and not self._is_account_profile
        and not self._global
        and self._icon_button is not None
    ):
        bui.buttonwidget(edit=self._icon_button, label=icon)


def _sandbox_edit_profile_icon_get_more(self: EditProfileWindow) -> None:
    if not _is_sandbox_launch():
        _original_edit_profile_icon_get_more(self)
        return
    origin = self._icon_button
    self.main_window_replace(
        lambda: SandboxStoreWindow(
            origin_widget=origin,
            auxiliary_style=False,
            category='icons',
        )
    )


def _sandbox_edit_profile_character_get_more(
    self: EditProfileWindow,
) -> None:
    if not _is_sandbox_launch():
        _original_edit_profile_character_get_more(self)
        return
    origin = self._character_button
    self.main_window_replace(
        lambda: SandboxStoreWindow(
            origin_widget=origin,
            auxiliary_style=False,
            category='characters',
        )
    )


def _sandbox_edit_profile_local_info(self: EditProfileWindow) -> None:
    """Describe sandbox-local profiles without the stock upgrade claim."""
    if not _is_sandbox_launch():
        _original_edit_profile_local_info(self)
        return
    from bauiv1lib.confirm import ConfirmWindow

    ConfirmWindow(
        'This profile, its character, colors, and icon are stored only in '
        'Creative Sandbox. They never sync to an account.',
        cancel_button=False,
        width=600,
        height=250,
        origin_widget=self._account_type_info_button,
    )


def _sandbox_map_select_store_press(
    self: PlaylistMapSelectWindow,
) -> None:
    if not _is_sandbox_launch():
        _original_map_select_store_press(self)
        return
    if not self.main_window_has_control():
        return
    self._selected_get_more_maps = True
    _show_sandbox_store(self._get_more_maps_button, category='maps')


def _sandbox_add_game_get_more_press(
    self: PlaylistAddGameWindow,
) -> None:
    if not _is_sandbox_launch():
        _original_add_game_get_more_press(self)
        return
    _show_sandbox_store(self._get_more_games_button, category='minigames')


class SandboxPurchaseWindow(bui.Window):
    """Choose which local sandbox balance to use for one item."""

    def __init__(
        self,
        offer: _LocalStoreOffer,
        on_complete: Callable[[], Any],
        origin_widget: bui.Widget | None = None,
    ) -> None:
        self._offer = offer
        self._on_complete = on_complete
        width = 520.0
        height = 285.0
        uiscale = bui.app.ui_v1.uiscale
        scale_origin = (
            origin_widget.get_screen_space_center()
            if origin_widget is not None
            else None
        )
        super().__init__(
            root_widget=bui.containerwidget(
                parent=bui.get_special_widget('overlay_stack'),
                size=(width, height),
                transition='in_scale',
                toolbar_visibility='menu_minimal_no_back',
                scale_origin_stack_offset=scale_origin,
                scale=(
                    1.8
                    if uiscale is bui.UIScale.SMALL
                    else 1.35 if uiscale is bui.UIScale.MEDIUM else 1.0
                ),
                color=(0.30, 0.23, 0.36),
                darken_behind=True,
            )
        )

        bui.textwidget(
            parent=self._root_widget,
            position=(width * 0.5, height - 54),
            size=(0, 0),
            h_align='center',
            v_align='center',
            text=_local_item_name(offer),
            color=bui.app.ui_v1.title_color,
            scale=1.05,
            maxwidth=width * 0.82,
        )
        bui.textwidget(
            parent=self._root_widget,
            position=(width * 0.5, height - 94),
            size=(0, 0),
            h_align='center',
            v_align='center',
            text='LOCAL SANDBOX PURCHASE - never synced',
            color=(0.35, 0.9, 1.0),
            scale=0.58,
            maxwidth=width * 0.9,
        )

        tokens, tickets, gold_pass = _read_local_wallet()
        balance_text = (
            'Gold Pass: unlimited local spending'
            if gold_pass
            else f'Balance: {tokens:,} tokens  |  {tickets:,} tickets'
        )
        bui.textwidget(
            parent=self._root_widget,
            position=(width * 0.5, height - 125),
            size=(0, 0),
            h_align='center',
            v_align='center',
            text=balance_text,
            color=(0.75, 0.75, 0.8),
            scale=0.62,
            maxwidth=width * 0.9,
        )

        token_char = bui.charstr(bui.SpecialChar.TOKEN)
        ticket_char = bui.charstr(bui.SpecialChar.TICKET)
        token_button = bui.buttonwidget(
            parent=self._root_widget,
            position=(42, 72),
            size=(205, 68),
            autoselect=True,
            label=(
                f'{token_char} UNLIMITED'
                if gold_pass
                else f'{token_char} {offer.token_cost:,}'
            ),
            color=(0.35, 0.55, 0.22),
            on_activate_call=bui.WeakCallStrict(self._buy, 'tokens'),
        )
        ticket_button = bui.buttonwidget(
            parent=self._root_widget,
            position=(273, 72),
            size=(205, 68),
            autoselect=True,
            label=(
                f'{ticket_char} UNLIMITED'
                if gold_pass
                else f'{ticket_char} {offer.ticket_cost:,}'
            ),
            color=(0.28, 0.48, 0.62),
            on_activate_call=bui.WeakCallStrict(self._buy, 'tickets'),
        )
        cancel_button = bui.buttonwidget(
            parent=self._root_widget,
            position=(185, 18),
            size=(150, 42),
            autoselect=True,
            label=bui.Lstr(resource='cancelText'),
            on_activate_call=self._close,
        )
        bui.widget(edit=token_button, right_widget=ticket_button)
        bui.widget(edit=ticket_button, left_widget=token_button)
        bui.containerwidget(
            edit=self._root_widget,
            cancel_button=cancel_button,
            selected_child=token_button,
            start_button=token_button,
        )

    def _buy(self, currency: str) -> None:
        success, message = _buy_local_item(self._offer.itemid, currency)
        bui.screenmessage(
            message,
            color=(0.2, 1.0, 0.35) if success else (1.0, 0.25, 0.2),
        )
        if not success:
            builtinassets.audio.error.get().play()
            return
        builtinassets.audio.cash_register.get().play()
        self._close()
        self._on_complete()

    def _close(self) -> None:
        if self._root_widget and not self._root_widget.transitioning_out:
            bui.containerwidget(edit=self._root_widget, transition='out_scale')


class SandboxStoreWindow(bui.MainWindow):
    """Fully local storefront backed by sandbox balances and ownership."""

    def __init__(
        self,
        transition: str | None = 'in_right',
        origin_widget: bui.Widget | None = None,
        auxiliary_style: bool = True,
        category: str = 'characters',
    ) -> None:
        self._auxiliary_style = auxiliary_style
        self._category = (
            category if category in _CATEGORY_ORDER else _CATEGORY_ORDER[0]
        )
        self._uiopenstate = bui.UIOpenState('creativesandboxstore')
        self._width = 920.0
        self._height = 650.0
        uiscale = bui.app.ui_v1.uiscale
        scale = (
            1.35
            if uiscale is bui.UIScale.SMALL
            else 1.08 if uiscale is bui.UIScale.MEDIUM else 0.9
        )
        screensize = bui.get_virtual_screen_size()
        vis_width = min(self._width - 70, screensize[0] / scale)
        vis_height = min(self._height - 70, screensize[1] / scale)
        self._vis_left = self._width * 0.5 - vis_width * 0.5
        self._vis_top = self._height * 0.5 + vis_height * 0.5 + 10

        super().__init__(
            root_widget=bui.containerwidget(
                size=(self._width, self._height),
                color=(0.30, 0.23, 0.36),
                scale=scale,
                toolbar_visibility='menu_full',
                toolbar_cancel_button_style=(
                    'close' if auxiliary_style else 'back'
                ),
            ),
            transition=transition,
            origin_widget=origin_widget,
            refresh_on_screen_size_changes=uiscale is bui.UIScale.SMALL,
        )
        bui.widget(edit=self._root_widget, allow_preserve_selection=False)

        if uiscale is bui.UIScale.SMALL:
            self._back_button = bui.get_special_widget('back_button')
            bui.containerwidget(
                edit=self._root_widget, on_cancel_call=self.main_window_back
            )
        else:
            self._back_button = bui.buttonwidget(
                parent=self._root_widget,
                id=f'{self.main_window_id_prefix}|back',
                position=(self._vis_left + 8, self._vis_top - 62),
                size=(58, 58),
                autoselect=True,
                label=bui.charstr(
                    bui.SpecialChar.CLOSE
                    if auxiliary_style
                    else bui.SpecialChar.BACK
                ),
                button_type=None if auxiliary_style else 'backSmall',
                on_activate_call=self.main_window_back,
            )
            bui.containerwidget(
                edit=self._root_widget, cancel_button=self._back_button
            )

        bui.textwidget(
            parent=self._root_widget,
            position=(self._width * 0.5, self._vis_top - 31),
            size=(0, 0),
            h_align='center',
            v_align='center',
            text='CREATIVE SANDBOX STORE',
            color=bui.app.ui_v1.title_color,
            scale=1.08,
            maxwidth=360,
        )
        bui.textwidget(
            parent=self._root_widget,
            position=(self._width * 0.5, self._vis_top - 64),
            size=(0, 0),
            h_align='center',
            v_align='center',
            text='LOCAL ONLY - no sign-in, payment, or cloud sync',
            color=(0.25, 0.95, 1.0),
            scale=0.58,
            maxwidth=430,
        )
        self._wallet_text = bui.textwidget(
            parent=self._root_widget,
            position=(self._width * 0.5 - 85, self._vis_top - 94),
            size=(0, 0),
            h_align='center',
            v_align='center',
            text='',
            color=(1.0, 0.8, 0.2),
            scale=0.66,
            maxwidth=540,
        )
        self._funds_button = bui.buttonwidget(
            parent=self._root_widget,
            id=f'{self.main_window_id_prefix}|funds',
            position=(self._width * 0.5 + 230, self._vis_top - 115),
            size=(135, 42),
            autoselect=True,
            label='Get Local Funds',
            text_scale=0.65,
            color=(0.42, 0.52, 0.18),
            on_activate_call=self._open_funds,
        )

        self._tab_buttons: dict[str, bui.Widget] = {}
        tab_width = 142.0
        tab_spacing = 8.0
        tabs_width = len(_CATEGORY_ORDER) * tab_width + (
            len(_CATEGORY_ORDER) - 1
        ) * tab_spacing
        tab_x = self._width * 0.5 - tabs_width * 0.5
        tab_y = self._vis_top - 158
        for index, tab in enumerate(_CATEGORY_ORDER):
            self._tab_buttons[tab] = bui.buttonwidget(
                parent=self._root_widget,
                id=f'{self.main_window_id_prefix}|tab{index}',
                position=(tab_x + index * (tab_width + tab_spacing), tab_y),
                size=(tab_width, 42),
                autoselect=True,
                label=_CATEGORY_LABELS[tab],
                text_scale=0.64,
                color=(0.28, 0.22, 0.35),
                on_activate_call=bui.WeakCallStrict(
                    self._set_category, tab
                ),
            )

        self._content_widget: bui.Widget | None = None
        self._refresh_content()

    @override
    def get_main_window_state(self) -> bui.MainWindowState:
        cls = type(self)
        auxiliary_style = self._auxiliary_style
        category = self._category
        return bui.BasicMainWindowState(
            create_call=lambda transition, origin_widget: cls(
                transition=transition,
                origin_widget=origin_widget,
                auxiliary_style=auxiliary_style,
                category=category,
            )
        )

    @override
    def main_window_should_preserve_selection(self) -> bool:
        return True

    def _set_category(self, category: str) -> None:
        if category == self._category:
            return
        self._category = category
        builtinassets.audio.swish.get().play()
        self._refresh_content()

    def _open_funds(self) -> None:
        gettokens_ui.show_get_tokens_window(
            origin_widget=self._funds_button
        )

    def _item_press(
        self, offer: _LocalStoreOffer, origin_widget: bui.Widget
    ) -> None:
        if not _is_sandbox_launch():
            bui.screenmessage(
                'Local store refused outside Creative Sandbox.',
                color=(1.0, 0.2, 0.2),
            )
            builtinassets.audio.error.get().play()
            return
        if offer.itemid in _read_local_purchases():
            bui.screenmessage(
                'Already owned in this local sandbox.',
                color=(0.2, 1.0, 0.35),
            )
            return
        SandboxPurchaseWindow(
            offer,
            on_complete=self._refresh_content,
            origin_widget=origin_widget,
        )

    def _refresh_content(self) -> None:
        if not self._root_widget or self._root_widget.transitioning_out:
            return
        if self._content_widget is not None and self._content_widget:
            self._content_widget.delete()
        for tab, widget in self._tab_buttons.items():
            bui.buttonwidget(
                edit=widget,
                color=(0.50, 0.30, 0.58)
                if tab == self._category
                else (0.28, 0.22, 0.35),
            )

        tokens, tickets, gold_pass, owned = _read_local_state()
        total = len(_get_local_store_offers())
        wallet = (
            'Tokens: INFINITE  |  Tickets: INFINITE'
            if gold_pass
            else f'Tokens: {tokens:,}  |  Tickets: {tickets:,}'
        )
        bui.textwidget(
            edit=self._wallet_text,
            text=f'{wallet}  |  Owned: {len(owned)}/{total}',
        )

        offers = [
            offer
            for offer in _get_local_store_offers().values()
            if offer.category == self._category
        ]
        offers.sort(
            key=lambda offer: (
                _local_item_name(offer).evaluate()
                if isinstance(_local_item_name(offer), bui.Lstr)
                else str(_local_item_name(offer))
            ).lower()
        )

        scroll_width = 790.0
        scroll_height = 365.0
        scroll_bottom = max(38.0, self._vis_top - 545.0)
        self._content_widget = scroll = bui.scrollwidget(
            parent=self._root_widget,
            id=f'{self.main_window_id_prefix}|scroll',
            position=(self._width * 0.5 - scroll_width * 0.5, scroll_bottom),
            size=(scroll_width, scroll_height),
            capture_arrows=True,
            simple_culling_v=20,
            border_opacity=0.35,
        )
        bui.widget(edit=scroll, autoselect=True)
        for tab, widget in self._tab_buttons.items():
            bui.widget(edit=widget, down_widget=scroll)
            if tab == self._category:
                bui.widget(edit=scroll, up_widget=widget)
        columns = 4
        card_width = 176.0
        card_height = 168.0
        xspacing = 15.0
        yspacing = 14.0
        rows = max(1, (len(offers) + columns - 1) // columns)
        sub_width = scroll_width - 28.0
        sub_height = rows * (card_height + yspacing) + 20.0
        sub = bui.containerwidget(
            parent=scroll,
            size=(sub_width, sub_height),
            background=False,
        )

        first_button: bui.Widget | None = None
        for index, offer in enumerate(offers):
            col = index % columns
            row = index // columns
            x = 12.0 + col * (card_width + xspacing)
            y = sub_height - 10.0 - (row + 1) * (card_height + yspacing)
            is_owned = offer.itemid in owned
            btn = bui.buttonwidget(
                parent=sub,
                id=f'{self.main_window_id_prefix}|item{index}',
                position=(x, y),
                size=(card_width, card_height),
                button_type='square',
                autoselect=True,
                label='',
                color=(0.23, 0.52, 0.28) if is_owned else (0.36, 0.27, 0.43),
            )
            bui.buttonwidget(
                edit=btn,
                on_activate_call=bui.WeakCallStrict(
                    self._item_press, offer, btn
                ),
            )
            if first_button is None:
                first_button = btn
            bui.widget(
                edit=btn, show_buffer_top=30, show_buffer_bottom=30
            )
            self._draw_offer_preview(sub, btn, offer, x, y, card_width)
            bui.textwidget(
                parent=sub,
                position=(x + card_width * 0.5, y + 47),
                size=(0, 0),
                h_align='center',
                v_align='center',
                draw_controller=btn,
                text=_local_item_name(offer),
                color=(1.0, 1.0, 1.0),
                scale=0.62,
                maxwidth=card_width * 0.88,
            )
            price_text = (
                'OWNED'
                if is_owned
                else (
                    f'{bui.charstr(bui.SpecialChar.TOKEN)} {offer.token_cost:,}'
                    f'  or  {bui.charstr(bui.SpecialChar.TICKET)} '
                    f'{offer.ticket_cost:,}'
                )
            )
            bui.textwidget(
                parent=sub,
                position=(x + card_width * 0.5, y + 20),
                size=(0, 0),
                h_align='center',
                v_align='center',
                draw_controller=btn,
                text=price_text,
                color=(0.35, 1.0, 0.45) if is_owned else (1.0, 0.82, 0.25),
                scale=0.52,
                maxwidth=card_width * 0.92,
            )

        if first_button is not None:
            bui.containerwidget(
                edit=sub, selected_child=first_button, visible_child=first_button
            )

    @staticmethod
    def _draw_offer_preview(
        parent: bui.Widget,
        button: bui.Widget,
        offer: _LocalStoreOffer,
        x: float,
        y: float,
        card_width: float,
    ) -> None:
        classic = babase.app.classic
        if classic is None:
            return
        center_x = x + card_width * 0.5
        if offer.appearance is not None:
            appearance = classic.spaz_appearances.get(offer.appearance)
            if appearance is not None:
                bui.imagewidget(
                    parent=parent,
                    position=(center_x - 43, y + 69),
                    size=(86, 86),
                    draw_controller=button,
                    texture=bui.gettexture(appearance.icon_texture),
                    tint_texture=bui.gettexture(appearance.icon_mask_texture),
                    tint_color=appearance.default_color or (1, 1, 1),
                    tint2_color=appearance.default_highlight or (1, 1, 1),
                    mask_texture=builtinassets.textures.character_icon_mask.get(),
                )
                return
        item = classic.store.get_store_items().get(offer.itemid, {})
        if offer.itemid.startswith('icons.'):
            bui.textwidget(
                parent=parent,
                position=(center_x, y + 108),
                size=(0, 0),
                h_align='center',
                v_align='center',
                draw_controller=button,
                text=item.get('icon', '?'),
                scale=2.15,
            )
            return
        texture_name: str | None = None
        if offer.itemid.startswith('games.'):
            texture_name = item.get('previewTex')
        elif offer.itemid.startswith('maps.'):
            map_type = item.get('map_type')
            if map_type is not None:
                texture_name = map_type.get_preview_texture_name()
        if texture_name:
            bui.imagewidget(
                parent=parent,
                position=(center_x - 58, y + 72),
                size=(116, 78),
                draw_controller=button,
                texture=bui.gettexture(texture_name),
            )
            return
        bui.textwidget(
            parent=parent,
            position=(center_x, y + 108),
            size=(0, 0),
            h_align='center',
            v_align='center',
            draw_controller=button,
            text='INFINITE',
            color=(1.0, 0.78, 0.2),
            scale=1.05,
            maxwidth=card_width * 0.8,
        )


class SandboxTokensWindow(_original_get_tokens_window):
    """The stock token-card layout backed by a local sandbox wallet."""

    def _update(self) -> None:
        # Never call the stock implementation here: it requires sign-in and
        # polls the cloud store. This local response contains display metadata
        # only and is never submitted anywhere.
        if not self._root_widget or self._root_widget.transitioning_out:
            return

        if self._state is self.State.LOADING:
            response = bacommon.cloud.StoreQueryResponse(
                result=bacommon.cloud.StoreQueryResponse.Result.SUCCESS,
                tokens=_read_local_wallet()[0],
                gold_pass=False,
                available_purchases=[
                    bacommon.cloud.StoreQueryResponse.Purchase(
                        purchaseid=itemid
                    )
                    for itemid in (*_TOKEN_PACKS, 'gold_pass')
                ],
                token_info_url='',
            )
            self._last_query_response = response
            self._update_state(self.State.SHOWING_STORE)
        else:
            self._update_store_state()

    def _build_store_for_response(
        self, response: bacommon.cloud.StoreQueryResponse
    ) -> None:
        # Replace native price/unavailable captions before the stock layout
        # creates its text widgets. The artwork and navigation remain stock.
        for buttondef in self._buttondefs:
            for txtdef in buttondef.txtdefs:
                if txtdef.text is gettokens_ui.TextContents.PRICE:
                    txtdef.text = (
                        'ENABLE LOCALLY'
                        if buttondef.itemid == 'gold_pass'
                        else 'ADD LOCALLY'
                    )
        super()._build_store_for_response(response)
        self._update_store_state()

    def _purchase_press(self, itemid: str) -> None:
        # This subclass must never fall through to plus.purchase(), even if it
        # somehow survives outside the intended launcher/config combination.
        if not _is_sandbox_launch():
            bui.screenmessage(
                'Local wallet refused outside Creative Sandbox.',
                color=(1.0, 0.2, 0.2),
            )
            builtinassets.audio.error.get().play()
            return

        tokens, tickets, gold_pass = _read_local_wallet()
        if itemid in _TOKEN_PACKS:
            amount = _TOKEN_PACKS[itemid]
            tokens = min(_MAX_LOCAL_BALANCE, tokens + amount)
            _write_local_wallet(tokens, tickets, gold_pass)
            bui.screenmessage(
                f'LOCAL SANDBOX: +{amount:,} tokens  |  Total {tokens:,}',
                color=(1.0, 0.8, 0.15),
            )
        elif itemid == 'gold_pass':
            gold_pass = True
            tokens = _MAX_LOCAL_BALANCE
            tickets = _MAX_LOCAL_BALANCE
            _write_local_wallet(tokens, tickets, gold_pass)
            bui.screenmessage(
                'LOCAL SANDBOX GOLD PASS ON: 99,999,999 tokens and tickets.',
                color=(1.0, 0.75, 0.1),
            )
        else:
            bui.screenmessage(
                f'Unknown local card: {itemid}', color=(1.0, 0.2, 0.2)
            )
            builtinassets.audio.error.get().play()
            return

        builtinassets.audio.cash_register.get().play()
        self._update_store_state()

    def _update_store_state(self) -> None:
        tokens, tickets, gold_pass = _read_local_wallet()
        token_text = 'INFINITE' if gold_pass else f'{tokens:,}'
        ticket_text = 'INFINITE' if gold_pass else f'{tickets:,}'
        status = (
            f'LOCAL SANDBOX WALLET  |  Tokens: {token_text}'
            f'  |  Tickets: {ticket_text}'
        )
        color = (1.0, 0.8, 0.2)

        bui.textwidget(
            edit=self._title_text,
            text='Get Local Sandbox Tokens',
            maxwidth=420,
        )
        bui.textwidget(
            edit=self._status_text,
            position=(self._width * 0.5, self._yoffs - 135),
            color=color,
            scale=0.65,
            text=status,
        )

    def _on_learn_more_press(self, url: str) -> None:
        del url
        bui.screenmessage(
            'These balances exist only in Creative Sandbox and never sync.',
            color=(0.4, 0.9, 1.0),
        )


def _sandbox_root_get_tokens_press() -> None:
    """Open local cards without the stock sign-in requirement."""
    if not _is_sandbox_launch():
        return
    gettokens_ui.show_get_tokens_window(
        origin_widget=bui.get_special_widget('get_tokens_button'),
        toggle=True,
    )


def _sandbox_root_account_press() -> None:
    """Keep sign-in/account state outside the isolated sandbox process."""
    if not _is_sandbox_launch():
        return
    _show_online_blocked()
    builtinassets.audio.error.get().play()


def _sandbox_root_achievements_press() -> None:
    """Show locally cached achievement progress without requiring sign-in."""
    if not _is_sandbox_launch():
        return
    from bauiv1lib.achievements import AchievementsWindow

    button = bui.get_special_widget('achievements_button')
    bui.app.ui_v1.auxiliary_window_activate(
        win_type=AchievementsWindow,
        win_create_call=lambda: AchievementsWindow(origin_widget=button),
    )


def _show_sandbox_store(
    origin_widget: bui.Widget | None = None,
    category: str = 'characters',
) -> None:
    if not _is_sandbox_launch():
        return
    bui.app.ui_v1.auxiliary_window_activate(
        win_type=SandboxStoreWindow,
        win_create_call=lambda: SandboxStoreWindow(
            origin_widget=origin_widget, category=category
        ),
    )


def _sandbox_root_store_press() -> None:
    """Open the isolated local catalog without a sign-in requirement."""
    if not _is_sandbox_launch():
        return
    _show_sandbox_store(bui.get_special_widget('store_button'))


def _ensure_root_get_tokens_patch() -> bool:
    """Install/reinstall the root + callback once Classic mode provides it."""
    global _original_root_get_tokens_call

    ui = bui.app.ui_v1
    root_key = ui.RootUIElement.GET_TOKENS_BUTTON
    current = ui.root_ui_calls.get(root_key)
    if current is _sandbox_root_get_tokens_press:
        return True
    if current is None:
        return False
    # App-mode recreation can register a fresh bound callback. Always retain
    # the most recent non-sandbox value so shutdown never restores a stale one.
    _original_root_get_tokens_call = current
    ui.root_ui_calls[root_key] = _sandbox_root_get_tokens_press
    return True


def _ensure_root_account_patch() -> bool:
    global _original_root_account_call

    ui = bui.app.ui_v1
    root_key = ui.RootUIElement.ACCOUNT_BUTTON
    current = ui.root_ui_calls.get(root_key)
    if current is _sandbox_root_account_press:
        return True
    if current is None:
        return False
    _original_root_account_call = current
    ui.root_ui_calls[root_key] = _sandbox_root_account_press
    return True


def _ensure_root_achievements_patch() -> bool:
    global _original_root_achievements_call

    ui = bui.app.ui_v1
    root_key = ui.RootUIElement.ACHIEVEMENTS_BUTTON
    current = ui.root_ui_calls.get(root_key)
    if current is _sandbox_root_achievements_press:
        return True
    if current is None:
        return False
    _original_root_achievements_call = current
    ui.root_ui_calls[root_key] = _sandbox_root_achievements_press
    return True


def _ensure_root_store_patch() -> bool:
    """Install/reinstall the sandbox Store callback after Classic startup."""
    global _original_root_store_call

    ui = bui.app.ui_v1
    root_key = ui.RootUIElement.STORE_BUTTON
    current = ui.root_ui_calls.get(root_key)
    if current is _sandbox_root_store_press:
        return True
    if current is None:
        return False
    _original_root_store_call = current
    ui.root_ui_calls[root_key] = _sandbox_root_store_press
    return True


def _ensure_root_ui_patches() -> bool:
    """Keep signed-out local entry points installed."""
    _force_sandbox_signed_out()
    account_ready = _ensure_root_account_patch()
    achievements_ready = _ensure_root_achievements_patch()
    tokens_ready = _ensure_root_get_tokens_patch()
    store_ready = _ensure_root_store_patch()
    _sync_root_wallet_display()
    _sync_local_coop_visibility()
    return (
        account_ready
        and achievements_ready
        and tokens_ready
        and store_ready
    )


def _install_patches() -> None:
    """Install all patches atomically, rolling back on an error."""
    global _PATCHED
    global _original_root_account_call, _original_root_achievements_call
    global _original_root_get_tokens_call, _original_root_store_call
    if _PATCHED:
        return

    targets: list[tuple[Any, str, Any, Any]] = [
        (
            spazappearance,
            'get_appearances',
            _sandbox_get_appearances,
            _original_get_appearances,
        ),
        (
            StoreSubsystem,
            'get_unowned_maps',
            _sandbox_get_unowned_maps,
            _original_get_unowned_maps,
        ),
        (
            StoreSubsystem,
            'get_unowned_game_types',
            _sandbox_get_unowned_game_types,
            _original_get_unowned_game_types,
        ),
        (
            ClassicAppSubsystem,
            'required_purchases_for_game',
            _sandbox_required_purchases_for_game,
            _original_required_purchases_for_game,
        ),
        (
            AccountV1Subsystem,
            'get_purchased_icons',
            _sandbox_get_purchased_icons,
            _original_get_purchased_icons,
        ),
        (
            bs,
            'get_player_profile_icon',
            _sandbox_get_player_profile_icon,
            _original_get_player_profile_icon,
        ),
        (
            Chooser,
            '_getname',
            _sandbox_chooser_getname,
            _original_chooser_getname,
        ),
        (
            bs,
            'connect_to_party',
            _sandbox_connect_to_party,
            _original_connect_to_party,
        ),
        (
            bs,
            'set_public_party_enabled',
            _sandbox_set_public_party_enabled,
            _original_set_public_party_enabled,
        ),
        (
            MainMenuWindow,
            '_gather_press',
            _sandbox_main_menu_gather_press,
            _original_main_menu_gather_press,
        ),
        (
            PlayWindow,
            '_coop',
            _sandbox_play_coop,
            _original_play_coop,
        ),
        (
            CoopBrowserWindow,
            '_update',
            _sandbox_coop_update,
            _original_coop_update,
        ),
        (
            CoopBrowserWindow,
            'run_tournament',
            _sandbox_coop_run_tournament,
            _original_coop_run_tournament,
        ),
        (
            CoopBrowserWindow,
            'run_game',
            _sandbox_coop_run_game_public,
            _original_coop_run_game_public,
        ),
        (
            CoopBrowserWindow,
            '_run_game',
            _sandbox_coop_run_game,
            _original_coop_run_game,
        ),
        (
            InventoryUIController,
            'fulfill_request',
            _sandbox_inventory_fulfill_request,
            _original_inventory_fulfill_request,
        ),
        (
            CharacterPicker,
            '_on_store_press',
            _sandbox_character_picker_store_press,
            _original_character_picker_store_press,
        ),
        (
            IconPicker,
            '_on_store_press',
            _sandbox_icon_picker_store_press,
            _original_icon_picker_store_press,
        ),
        (
            EditProfileWindow,
            '__init__',
            _sandbox_edit_profile_init,
            _original_edit_profile_init,
        ),
        (
            EditProfileWindow,
            'on_icon_picker_pick',
            _sandbox_edit_profile_icon_pick,
            _original_edit_profile_icon_pick,
        ),
        (
            EditProfileWindow,
            'on_icon_picker_get_more_press',
            _sandbox_edit_profile_icon_get_more,
            _original_edit_profile_icon_get_more,
        ),
        (
            EditProfileWindow,
            'on_character_picker_get_more_press',
            _sandbox_edit_profile_character_get_more,
            _original_edit_profile_character_get_more,
        ),
        (
            EditProfileWindow,
            'show_local_profile_info',
            _sandbox_edit_profile_local_info,
            _original_edit_profile_local_info,
        ),
        (
            PlaylistMapSelectWindow,
            '_on_store_press',
            _sandbox_map_select_store_press,
            _original_map_select_store_press,
        ),
        (
            PlaylistAddGameWindow,
            '_on_get_more_games_press',
            _sandbox_add_game_get_more_press,
            _original_add_game_get_more_press,
        ),
        (
            gettokens_ui,
            'GetTokensWindow',
            SandboxTokensWindow,
            _original_get_tokens_window,
        ),
    ]

    for owner, name, _replacement, original in targets:
        if getattr(owner, name, None) is not original:
            raise RuntimeError(f'Unexpected pre-existing patch: {name}')

    applied: list[tuple[Any, str, Any]] = []
    try:
        for owner, name, replacement, original in targets:
            setattr(owner, name, replacement)
            applied.append((owner, name, original))
    except Exception:
        for owner, name, original in reversed(applied):
            setattr(owner, name, original)
        raise

    _PATCHED = True
    try:
        _ensure_root_ui_patches()
    except Exception:
        _remove_patches()
        raise


def _remove_patches() -> None:
    global _PATCHED
    global _original_root_account_call, _original_root_achievements_call
    global _original_root_get_tokens_call, _original_root_store_call
    if not _PATCHED:
        return
    _remove_local_coop_visibility()
    spazappearance.get_appearances = _original_get_appearances
    StoreSubsystem.get_unowned_maps = _original_get_unowned_maps
    StoreSubsystem.get_unowned_game_types = _original_get_unowned_game_types
    ClassicAppSubsystem.required_purchases_for_game = (
        _original_required_purchases_for_game
    )
    AccountV1Subsystem.get_purchased_icons = _original_get_purchased_icons
    bs.get_player_profile_icon = _original_get_player_profile_icon
    Chooser._getname = _original_chooser_getname
    bs.connect_to_party = _original_connect_to_party
    bs.set_public_party_enabled = _original_set_public_party_enabled
    MainMenuWindow._gather_press = _original_main_menu_gather_press
    PlayWindow._coop = _original_play_coop
    CoopBrowserWindow._update = _original_coop_update
    CoopBrowserWindow.run_tournament = _original_coop_run_tournament
    CoopBrowserWindow.run_game = _original_coop_run_game_public
    CoopBrowserWindow._run_game = _original_coop_run_game
    InventoryUIController.fulfill_request = _original_inventory_fulfill_request
    CharacterPicker._on_store_press = _original_character_picker_store_press
    IconPicker._on_store_press = _original_icon_picker_store_press
    EditProfileWindow.__init__ = _original_edit_profile_init
    EditProfileWindow.on_icon_picker_pick = _original_edit_profile_icon_pick
    EditProfileWindow.on_icon_picker_get_more_press = (
        _original_edit_profile_icon_get_more
    )
    EditProfileWindow.on_character_picker_get_more_press = (
        _original_edit_profile_character_get_more
    )
    EditProfileWindow.show_local_profile_info = _original_edit_profile_local_info
    PlaylistMapSelectWindow._on_store_press = _original_map_select_store_press
    PlaylistAddGameWindow._on_get_more_games_press = (
        _original_add_game_get_more_press
    )
    gettokens_ui.GetTokensWindow = _original_get_tokens_window
    ui = bui.app.ui_v1

    root_key = ui.RootUIElement.ACCOUNT_BUTTON
    if ui.root_ui_calls.get(root_key) is _sandbox_root_account_press:
        if _original_root_account_call is not None:
            ui.root_ui_calls[root_key] = _original_root_account_call
        else:
            ui.root_ui_calls.pop(root_key, None)
    _original_root_account_call = None

    root_key = ui.RootUIElement.ACHIEVEMENTS_BUTTON
    if ui.root_ui_calls.get(root_key) is _sandbox_root_achievements_press:
        if _original_root_achievements_call is not None:
            ui.root_ui_calls[root_key] = _original_root_achievements_call
        else:
            ui.root_ui_calls.pop(root_key, None)
    _original_root_achievements_call = None

    root_key = ui.RootUIElement.GET_TOKENS_BUTTON
    if ui.root_ui_calls.get(root_key) is _sandbox_root_get_tokens_press:
        if _original_root_get_tokens_call is not None:
            ui.root_ui_calls[root_key] = _original_root_get_tokens_call
        else:
            ui.root_ui_calls.pop(root_key, None)
    _original_root_get_tokens_call = None

    root_key = ui.RootUIElement.STORE_BUTTON
    if ui.root_ui_calls.get(root_key) is _sandbox_root_store_press:
        if _original_root_store_call is not None:
            ui.root_ui_calls[root_key] = _original_root_store_call
        else:
            ui.root_ui_calls.pop(root_key, None)
    _original_root_store_call = None
    _PATCHED = False


# ba_meta export babase.Plugin
class CreativeSandboxPlugin(babase.Plugin):
    """Unlock local content only in the isolated Creative Sandbox."""

    def __init__(self) -> None:
        self._root_patch_timer: babase.AppTimer | None = None

    def on_app_running(self) -> None:
        if not _is_sandbox_launch():
            return

        _install_patches()

        # Plugin startup can precede ClassicAppMode registering its root UI
        # callbacks. Retry gently so the local Store and + buttons survive
        # app-mode/UI recreation later in the process.
        self._root_patch_timer = babase.AppTimer(
            1.0, _ensure_root_ui_patches, repeat=True
        )
        babase.apptimer(0.75, self._announce_status)

    def on_app_shutdown(self) -> None:
        self._root_patch_timer = None
        _remove_patches()

    def has_settings_ui(self) -> bool:
        """Provide a guaranteed local-store entry point."""
        return _is_sandbox_launch()

    def show_settings_ui(self, source_widget: Any | None) -> None:
        _show_sandbox_store(origin_widget=source_widget)

    @staticmethod
    def _announce_status() -> None:
        if not _is_sandbox_launch():
            return
        babase.screenmessage(
            'CREATIVE SANDBOX: offline local play, Store, and inventory ready.',
            color=(0.2, 1.0, 0.35),
        )

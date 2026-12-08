import os

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

import pytest

from gamesub_overlay import hud_i18n, hud_patch, paths


def test_templates_and_segments():
    t = hud_i18n.Translator('en', {'红色': 'red', '白人男性': 'white male'})
    assert t.translate('刚刚') == 'Just now'
    assert t.translate('5秒前') == '5s ago'
    assert t.translate('请求追加特警') == 'Requesting more SWAT'
    assert t.translate('空中单位在途') == 'Air unit en route'
    assert t.translate('4-8-4 警力') == 'Unit 4-8-4'
    assert t.translate('红色T恤') == 'Red T-shirt'                      # segmented
    assert t.translate('白人男性，中等身高和体型') == 'White male, medium height and build'
    assert t.translate('40多岁的黑人女性') == 'Black female in their 40s'
    assert t.translate('电台：') == 'Radio: '                           # trailing space kept
    assert t.translate('完全未知的词') == '完全未知的词'
    assert '完全未知的词' in t.unknown
    assert t.translate('plain English') == 'plain English'


def test_spanish_falls_back_to_english():
    t = hud_i18n.Translator('es')
    assert t.translate('刚刚') == 'Ahora'
    assert t.translate('钉带已设置') == 'Banda de clavos colocada'
    assert t.translate('多辆巡逻车无法继续执勤') == 'Several patrol cars out of action'


def test_traditional_and_simplified():
    assert hud_i18n.Translator('zh-Hant').translate('调度中心') == '調度中心'
    simplified = hud_i18n.Translator('zh-Hans')
    assert not simplified.active and simplified.translate('调度中心') == '调度中心'


def test_title_case():
    assert hud_i18n.title_case("fabiola's unisex salon on nw 7th ave") == "Fabiola's Unisex Salon on NW 7th Ave"


def test_patches_apply_to_upstream_hud():
    police, problems = hud_patch.patch_police((paths.HUD_DIR / 'PoliceChannelOverlay.qml').read_text('utf-8'))
    assert problems == []
    assert 'advanceWidth(singleLine)' in police                      # subtitle measurements untouched
    caption, problems = hud_patch.patch_caption((paths.HUD_DIR / 'GameSubCaption.qml').read_text('utf-8'))
    assert problems == [] and 'gsTr.t("电台：")' in caption


def test_wrap_skips_subtitle_lines():
    src = '\n'.join(['Item {', '    HudText {', '        text: ticker.singleLine', '    }',
                     '    HudText {', '        text: root.label', '    }', '}'])
    out, n = hud_patch.wrap_text_bindings(src)
    assert n == 1
    assert 'text: ticker.singleLine' in out and 'text: gsTr.t(root.label' in out


@pytest.fixture(scope='module')
def app():
    from PySide6.QtGui import QGuiApplication
    return QGuiApplication.instance() or QGuiApplication([])


def test_patched_hud_loads(app):
    from gamesub_overlay import overlay
    translator = hud_i18n.HudTranslator('en')
    win = overlay.HudWindow(translator)
    assert win.patched and not win.patch_problem, win.warnings
    win.load(hud_i18n.HudTranslator('zh-Hans'))      # also patched: the caption style needs it
    assert win.patched and not win.patch_problem, win.warnings


def test_caption_style_patch_and_colours():
    from gamesub_overlay import hud_style
    caption, problems = hud_patch.patch_caption((paths.HUD_DIR / 'GameSubCaption.qml').read_text('utf-8'))
    assert problems == []
    assert 'gsStyle.primaryColor' in caption and 'gsStyle.basePx' in caption and '#FAFAFA' not in caption
    style = hud_style.CaptionStyle()
    assert (style.primaryColor, style.outlineColor, style.basePx) == ('#FAFAFA', '#141418', 27.0)
    style.update('black', 3)
    assert style.primaryColor == '#141418' and style.outlineColor == '#F2F2F2' and style.basePx == 38.0
    style.update('#123456', -1)
    assert style.primaryColor == '#123456' and style.basePx == 20.0
    style.update('not a colour', 99)
    assert style.primaryColor == '#FAFAFA' and style.basePx == 27.0

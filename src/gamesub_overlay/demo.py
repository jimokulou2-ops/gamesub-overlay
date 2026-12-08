"""Static sample content for checking the overlay's look and placement without the game."""

from .capture import clock_us


def _line(key, source, zh, en, **extra):
    return dict(visible=True, audioId=key, source=source, translation=zh, original=en, **extra)


def sample_state(kind: str) -> dict:
    now = clock_us() / 1e6
    if kind == 'radio':
        return dict(caption=_line('demo-radio', 'radio', '这里是电台字幕示例：周末沿海公路车多，出门记得早点出发。',
                                  'This is a sample radio line: the coast road gets busy on weekends.'))
    if kind == 'npc':
        return dict(caption=_line('demo-npc', 'npc', '路人对白示例：前面路口左转，过了停车场就到了。',
                                  'Sample pedestrian line: turn left at the junction, it is past the parking lot.'))
    if kind == 'music':
        verses = [('Streetlights coming on', '路灯逐盏亮起'),
                  ('We keep moving along the coast', '我们沿着海岸一直向前'),
                  ('Somebody waits at the next turn', '下一个路口还有人在等')]
        return dict(music=dict(visible=True, audioId='demo-lyrics', title='示例歌曲', artist='GameSub Overlay',
                               currentIndex=1, positionSeconds=5,
                               cues=[dict(index=i, original=en, translation=zh, startSeconds=i * 4,
                                          endSeconds=(i + 1) * 4) for i, (en, zh) in enumerate(verses)]))
    if kind == 'police':
        t = now - 1
        # Typical values from the police metadata, so the demo also shows the HUD label translation.
        status = dict(visual=dict(state='lost', updatedAt=t), search=dict(state='active', updatedAt=t),
                      wantedStyle=dict(state='pursuit', updatedAt=t),
                      appearances=[dict(subjectId='suspect_single', description='白人男性，中等身高和体型',
                                        marking='帮派纹身', updatedAt=t - 20)],
                      threat=dict(label='可能携带武器', certainty='possible', updatedAt=t - 15),
                      mobility=dict(mode='car', description='高速行驶', colorKey='green', colorLabel='绿色',
                                    updatedAt=t),
                      location=dict(place='车辆后方', updatedAt=t),
                      deployments=[dict(unit='空中单位', stage='en_route', updatedAt=t - 5),
                                   dict(unit='路障', stage='requested', updatedAt=t - 8)],
                      lastReport=dict(confirmed=True, updatedAt=t))
        calls = [_line('demo-police', 'police', '各单位注意，这是警用频道字幕示例。',
                       'All units, this is a sample police radio line.', speakerRole='dispatcher', updatedAt=t)]
        return dict(policeStatus=status, caption=dict(visible=True, channels=calls))
    raise ValueError(kind)


DEMO_KINDS = ('radio', 'npc', 'music', 'police')

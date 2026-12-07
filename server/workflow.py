"""Compare the inputs that actually affect rendered and approved output."""


def render_inputs(item):
    silent = bool(item.get('silent'))
    scenes = []
    for scene in item.get('scenes', []):
        data = {key: scene.get(key, '') for key in ('image', 'text')}
        data['duration'] = float(scene.get('duration', 4))
        if not silent:
            data.update({key: scene.get(key, '') for key in ('audio', 'narration', 'spoken_text')})
        scenes.append(data)
    return {'silent': silent, 'scenes': scenes}


def approved_content(item):
    return {key: item.get(key) for key in ('caption', 'affiliate_url', 'subid', 'link_checked', 'video')}

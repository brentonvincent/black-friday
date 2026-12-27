"""Registry of sounds. A recipe is a function (r, v) -> samples, where r is a random generator seeded by the sound's name and variant number v.
Levels are chosen here once, by loudness and not by peak: `punch` = loudest 50 ms, `lufs` = average loudness (loops, music), both as the player hears them
at the sound's reference distance with all volume sliders at 1. make.py measures each file and writes the matching play gain into it."""
import synth as S

SOUNDS = {}


class Sound:
    def __init__(self, name, fn, group, variants, punch, lufs, pitch, vary_db, prio, loop, stream, pcm, peak, half):
        self.__dict__.update(name=name, fn=fn, group=group, variants=variants, punch=punch, lufs=lufs, pitch=pitch, vary_db=vary_db, prio=prio, loop=loop, stream=stream, pcm=pcm, peak=peak, half=half)

    def files(self):
        return [(self.name if self.variants == 1 else f"{self.name}_{v}", v) for v in range(self.variants)]

    def render(self, v):
        return self.fn(S.rng(self.name, v), v)


def sound(name, group, variants=1, punch=None, lufs=None, pitch=0.0, vary_db=0.0, prio=100, loop=False, stream=False, pcm=False, peak=.94, half=False):
    """Decorator. pitch: random change per play (0.03 = 3%), vary_db: random level per play. pcm=True keeps 16-bit samples (short, quiet or tonal sounds).
    half=True stores 24 kHz: for long sounds with nothing above 10 kHz."""
    def deco(fn):
        assert name not in SOUNDS, name
        SOUNDS[name] = Sound(name, fn, group, variants, punch, lufs, pitch, vary_db, prio, loop, stream, pcm, peak, half)
        return fn
    return deco


def register(name, fn, group, **k):
    sound(name, group, **k)(fn)

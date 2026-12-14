# Audio for a liminal office (Roblox, late 2026)

Brief playbook: fluorescent hum, room tone, footsteps on carpet, small-office acoustics with the
Audio API. Research date 2026-12-14.

## 1. Official facts

| Fact | Source, date |
|---|---|
| Audio API objects: `AudioPlayer` (plays an asset), `AudioEmitter` (3D speaker), `AudioListener` (3D microphone), `AudioDeviceOutput` (player's speakers), `Wire` (SourceInstance -> TargetInstance), effects such as `AudioEqualizer`, `AudioCompressor`, `AudioReverb`, `AudioFilter`. `Sound`/`SoundGroup`/`SoundEffect` are discouraged in favour of these. | [Audio objects](https://create.roblox.com/docs/audio/objects) |
| Listener placement: `SoundService.DefaultListenerLocation` (Default / None / Character / Camera). With Character or Camera an AudioDeviceOutput is created at runtime. | same; [SoundService ref](https://create.roblox.com/docs/reference/engine/classes/SoundService) |
| `AudioEmitter` distance curve: `SetDistanceAttenuation({ [distance] = volume })` (used when mode is Custom, the default); empty = inverse-square. `DistanceAttenuationBounds` default [4, 10000]. Angle curve via `SetAngleAttenuation` (0-180, up to 400 keys). Curves multiply. | [AudioEmitter ref](https://create.roblox.com/docs/reference/engine/classes/AudioEmitter) |
| `AudioInteractionGroup`: a listener hears an emitter only if they share a group. | AudioEmitter ref |
| `SoundService.AmbientReverb` affects legacy `Sound` only; Audio API needs `AudioReverb`. | SoundService ref |
| `AudioReverb` ranges: DecayTime 0.1-20 s, DecayRatio 0.1-1, Density 0.1-1, Diffusion 0.1-1, DryLevel / WetLevel -80..20 dB, EarlyDelayTime 0-0.3 s, LateDelayTime 0-0.1 s, HighCutFrequency 20-20k Hz, LowShelfFrequency 20-20k, LowShelfGain -36..12 dB. | [AudioReverb ref](https://create.roblox.com/docs/reference/engine/classes/AudioReverb) |
| **Acoustic Simulation** (client beta 2026-01-28, out of beta 2026-09-22): geometry-driven reverb, occlusion through walls and diffraction around corners for Audio API sounds. Enable `SoundService.AcousticSimulationEnabled` (off by default); emitters/listeners have their own `AcousticSimulationEnabled` (on). Materials: `PhysicalProperties.AcousticAbsorption` (more = fewer echoes), `Density` (occlusion), `BasePart.AudioCanCollide`. May lower accuracy or turn off to hold frame rate; behaviour differs on low-end devices. | [Acoustic Simulation](https://devforum.roblox.com/t/full-release-acoustic-simulation-emit-audio-with-presence/4307121) |
| `SoundService.CharacterSoundsUseNewApi`: default character sounds (footsteps) built from AudioPlayer/AudioEmitter. | SoundService ref; same thread |

## 2. What the room should sound like

- **Fluorescent hum**: magnetic ballasts hum at **twice mains frequency** with harmonics:
  120 Hz on 60 Hz grids (US), 100 Hz on 50 Hz grids ([Mains hum](https://en.wikipedia.org/wiki/Mains_hum)).
  Level 0's hum is American-office: 120 Hz fundamental, 240/360 Hz harmonics, plus a faint high
  buzz from tube ends. Loop it seamlessly (30-60 s, no audible loop point).
- **Room tone**: HVAC air, very low rumble, the absence of people. Not silence: silence reads as
  "game paused".
- **Footsteps on damp carpet**: soft, low, short thuds with a slight squelch on wet patches; no
  heel click; 6-10 variants, random pitch ±5%, volume ±2 dB, no repeats in a row. Leaving the
  carpet (concrete, tile) must change the sound.
- **Acoustics**: small, soft rooms (carpet, ceiling tile absorbing) are **dry**: short decay
  (~0.3-0.6 s), muted highs. Big open areas of Level 0 still don't echo like a hall because the
  ceiling tiles absorb; long decay is reserved for weird spaces.

## 3. Recipe

Ambient bed (2D, per player):
- `AudioPlayer` (room tone, Looping) -> `Wire` -> `AudioDeviceOutput` directly, low volume.

Hum (3D, per fixture cluster, not per fixture):
- One `AudioPlayer` per region cluster (e.g. every 3x3 troffers) -> `Wire` -> `AudioEmitter` on
  the cluster centre attachment. Distance curve e.g. `{ [0] = 1, [15] = 0.6, [40] = 0.15, [60] = 0 }`
  (studs; tune to the stud key). Stagger `TimePosition` and pitch slightly per cluster so
  neighbours don't phase. Flickering fixtures dip and crackle their hum in sync with the light.
- Budget: a few dozen active emitters at most. Enable only within ~60 studs (same culling pass
  as lights).

Footsteps:
- Either enable `CharacterSoundsUseNewApi` and replace the running sound, or run a client
  script on the Humanoid stride (time per step from WalkSpeed) that raycasts down and picks the
  set by the floor part's `MaterialVariant` name (Carpet, CarpetWet, Concrete). Play through an
  AudioEmitter on the character.

Acoustics:
- Preferred (2026): `SoundService.AcousticSimulationEnabled = true`, give the carpet and ceiling
  materials high `AcousticAbsorption` and walls moderate; let the engine produce occlusion
  between rooms. Test on a low-end device because it may switch off.
- Fallback / artistic control: insert an `AudioReverb` between player and output on the
  listener's path (Listener -> Reverb -> DeviceOutput). Start: DecayTime 0.45, Density 0.9,
  Diffusion 0.9, EarlyDelayTime 0.01, LateDelayTime 0.015, HighCutFrequency 5000,
  WetLevel -14 dB, DryLevel 0 dB. Tween to longer decay only in special spaces.
- Add an `AudioEqualizer`/`AudioFilter` low-pass on far emitters if acoustic simulation is off.

## 4. Common mistakes

1. Using legacy `Sound` + `SoundService.AmbientReverb` and expecting it to affect Audio API sounds.
2. A hum emitter per troffer (hundreds of emitters, phasing).
3. Large-hall reverb in a carpeted office.
4. Footsteps with hard-floor transients on carpet.
5. Hum at 50/60 Hz (inaudible on phones) instead of 100/120 Hz plus harmonics.
6. Audio and light flicker out of sync.

## 5. Critic checklist

- [ ] With eyes closed: hum, room tone and soft footsteps are audible, no loop seams in 2 min.
- [ ] Hum fades with distance and changes near a flickering fixture.
- [ ] Footsteps differ on carpet vs wet carpet vs hard floor.
- [ ] Reverb is short; no echo in an ordinary room.
- [ ] Active emitter count measured; acoustic simulation tested on a low device.

## 6. Builder prompt

> Use the Audio API only (AudioPlayer, AudioEmitter, Wire, AudioReverb), not Sound. Play a 2D
> room-tone bed, plus one 3D hum emitter per cluster of about nine troffers with a custom distance
> curve, culled beyond ~60 studs, phases and pitch staggered. Hum is 120 Hz plus harmonics with
> a light top buzz. Footsteps come from a client stride script choosing a set by the floor's
> MaterialVariant name, randomised in pitch and volume. Enable SoundService.AcousticSimulationEnabled
> with high absorption on carpet and ceiling tile; if it is off, use a short AudioReverb
> (DecayTime ~0.45 s, HighCut ~5 kHz, Wet ~-14 dB). Flicker events dip the hum together with the
> light.

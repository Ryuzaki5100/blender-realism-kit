# cx-stair recipe (carpeted office stair, level carpet)

Research: `research/blender/carpeted-stairs.md` (ADK 2013, Gradus/Tredsafe/Snuk nosing products).
1. Concrete step blocks with sloped soffit and closed strings (flight) or wall sides (core).
2. Separate tread and riser carpet pieces, 5.1 mm backed carpet, 0.8 mm hairline joint at tread back.
3. Aluminium carpet-in nosing channel (55 mm flange x 55 mm lip, 12 mm nose radius) with 40 mm ribbed dark PVC insert proud 1.5 mm; channel 2 mm proud of carpet.
4. Raked no-toe vinyl wall base 101.6 x 3.2 mm; glass balustrade + 42 mm steel rail on open strings; wall rails on brackets in the core.
5. Carpet = level carpet bake (l0-carpet v6) via `floor_materials.json`; wear in shader from UV layer "wear": lighter, flatter pile band 6-10 cm behind the nosing, no stains.
6. Build: `blender -b --factory-startup -P assemble.py -- --level level-0 --out build/realism/cx-stair`.

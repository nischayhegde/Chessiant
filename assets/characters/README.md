# Chessiant — Character Assets

Cartoon-alien cast for the Chessiant theme (PRD §5.4.5). All assets are **1024×1024 transparent PNGs**, generated with OpenAI `gpt-image-1.5` (high quality) from `roster.json`.

**Art direction:** bold ~3px dark outlines, flat fills + soft inner gradients, Duolingo-grade polish. Cosmic palette — alien-mint `#38E1B0`, cosmic-magenta `#FF6B9D`, star-gold `#FFC857`, nebula-blue `#5B8DEF`, deep-space `#14132B`.

To (re)generate: `python scripts/generate_characters.py` (idempotent — skips files that already exist; `--ids id1,id2` to redo specific ones).

---

## Nova — the good-alien mentor (`nova/`)

The single mascot and voice of all tutoring. Mint professor alien, star-gold antennae, scholarly spectacles. One PNG per mood:

`nova-idle` · `nova-happy` · `nova-cheer` · `nova-think` · `nova-point` · `nova-oops` · `nova-wave` · `nova-sleepy`

---

## Evil-alien opponent roster (`villains/`)

50 opponents across the 6 menace tiers, mapped to `botStrengthElo` bands. The 6 **canon** villains are the named roster from the PRD; the rest expand each band so the opponent-select screen has real variety. ☄ = menace level.

### Tier 1 · ☄ · Elo `< 700` — goofy minions (blunder a lot)
| id | name | vibe |
|---|---|---|
| `gloop` *(canon)* | Gloop, the Goo Minion | goofy blob, drools, blunders a lot |
| `blorptie` | Blorptie | wobbly party jelly |
| `snotch` | Snotch | sniffly booger goblin |
| `pipsqueek` | Pip-Squeek | baby alien in oversized helmet |
| `wobblo` | Wobblo | roly-poly tipper |
| `drooli` | Drooli | dopey big-tongue blob |
| `fuzzball-fenn` | Fuzzball Fenn | ball of innocent fluff |
| `gurgle` | Gurgle | hiccuping water-balloon |
| `munchie` | Munchie | always-snacking blob |

### Tier 2 · ☄☄ · Elo `700–899` — scrappy raiders
| id | name | vibe |
|---|---|---|
| `zib` *(canon)* | Zib, the Pebble Pirate | scrappy little raider |
| `skritch` | Skritch | ratty gremlin slinger |
| `niblet` | Niblet | coin-swiping bandit |
| `tark` | Tark | cocky little brawler |
| `yip` | Yip | hyperactive twin-dagger scout |
| `cinderbit` | Cinderbit | smoldering ember imp |
| `razzle` | Razzle | fox-like scavenger |
| `mookie` | Mookie | barnacle sea-pirate |
| `twitch` | Twitch | jittery insect raider |

### Tier 3 · ☄☄☄ · Elo `900–1099` — schemers & mechanics
| id | name | vibe |
|---|---|---|
| `kraxx` *(canon)* | Kraxx, the Scrap Mechanic | builds traps, schemes |
| `boltina` | Boltina | gadget tinkerer |
| `coggle` | Coggle | steampunk crab-bot |
| `sprocket` | Sprocket | antenna-dish schemer |
| `vance` | Vance the Trapsmith | tripwire trapper |
| `rusty-rik` | Rusty Rik | corroded scrap-bot |
| `glitcha` | Glitcha | digital-static trickster |
| `magneto-moe` | Magneto-Moe | magnet-headed schemer |
| `dr-fizzwick` | Dr. Fizzwick | mad potion tinkerer |

### Tier 4 · ☄☄☄☄ · Elo `1100–1319` — psychic schemers
| id | name | vibe |
|---|---|---|
| `vexa` *(canon)* | Vexa, the Mind-Leech | psychic schemer |
| `mesmra` | Mesmra | hypnotist |
| `whisper` | Whisper | shadow telepath |
| `cortex` | Cortex | brain-in-a-jar |
| `nyx-the-seer` | Nyx the Seer | fortune-telling oracle |
| `psyklops` | Psyklops | all-seeing eye |
| `lull` | Lull | eerie serene monk |
| `echo` | Echo | mirror doppelganger |
| `mindspike` | Mindspike | crackling psychic |

### Tier 5 · ☄☄☄☄☄ · Elo `1320–1699` — armored warlords
| id | name | vibe |
|---|---|---|
| `mordak` *(canon)* | Mordak, the Warlord | armored general |
| `general-krall` | General Krall | four-armed commander |
| `ironhide-vos` | Ironhide Vos | armored rhino brute |
| `saber-queen-vael` | Saber Queen Vael | elegant armored duelist |
| `brutus-gor` | Brutus Gor | war-hammer brute |
| `talon-marshal` | Talon Marshal | raptor armored striker |
| `cinder-general-mox` | Cinder General Mox | magma warlord |
| `warbringer-zeth` | Warbringer Zeth | horned banner-commander |

### Tier 6 · ☄☄☄☄☄☄ · Elo `≥ 1700` — cosmic overlords (final bosses)
| id | name | vibe |
|---|---|---|
| `xarr-voth` *(canon)* | Overlord Xarr'Voth | fearsome cosmic overlord |
| `empress-nullaris` | Empress Nullaris | void empress |
| `devourer-qthol` | The Devourer Q'thol | many-eyed cosmic horror |
| `astaroth-prime` | Astaroth Prime | celestial solar tyrant |
| `the-singularity` | The Singularity | collapsing-starlight being |
| `khaos-star-eater` | Khaos, the Star-Eater | star-devouring dragon |

---

Full metadata (names, taunts, Elo bands, visual prompts) lives in `roster.json`, which is the source of truth for both these assets and the future `src/lib/villains.ts` data module.

# VOID SURVIVORS – changelog pro týdenní Discord updaty

Pravidla:
- Každá změna ve hře, kterou uděláme, se zapíše sem do sekce **Unreleased** (anglicky, krátce, hráčským jazykem).
- Každý pátek v 18:00 (Praha) vyjde v Discordu v kanálu #🚀・updates jeden post ze sekce Unreleased.
  Pak se sekce přejmenuje na `## Update #N – <datum> (vX.Y.Z)` a vytvoří se nová prázdná Unreleased.
- Nikdy nezmiňovat AI. Nepsat, že je hra zdarma.
- Ping: `@🔔 Update Ping` (ne @everyone).

## Unreleased (Update #5 – pátek 25. 12. 2026)
Sem zapisovat všechny změny ve hře od 19. 12. ráno (anglicky, ve stejném stylu jako níže).

Přenos z Update #4: v Discordu jsme je jen naznačili v sekci „🔜 Already in the works“ – až budou v novém demu, oznámit je pořádně (podrobné body viz Update #4 níže):
- New hero KAGE'THAL, the Void Ronin (skeleton and animation, ninja flight, draws and sheathes the katana with his hands, natural arms).
- Game modes EASY / NORMAL / HARD / SILENT.
- The Ancient Leviathan reborn (new look, real skeleton, snake movement, COBRA and Scale Volley).
- Leaderboards by period + the DISCORD button (body níže v této sekci). Pozor: v postu stálo „daily, weekly, monthly and yearly“ – Daniel pak (19. 12. 5:44) chtěl místo ročního celkový (ALL TIME).
V Update #4 nezazněly vůbec (ověřit, jestli jsou v příštím demu, a případně oznámit): poutník se hýbe čistě (Fixes), Saturnovy prstence se točí plynule (Fixes).

Pozn.: body níže (19. 12.) jsou zatím jen ve větvi `crazygames` repa hry (nesloučeno do `main`, takže ve Steam demu zatím nejsou). Tlačítko DISCORD vede na https://discord.gg/WE2Jz9sRU (pozvánka od Daniela 19. 12.).

### 🌑 Gameplay
- Leaderboards by period: switch between DAILY, WEEKLY, MONTHLY and ALL TIME rankings for the longest time, most kills and highest level – every day is a fresh chance to take the top spot. Days reset at midnight UTC and weeks start on Monday; only NORMAL runs count, just like your all-time records.
- New DISCORD button on the title screen – one click takes you to our community server.

### 🐛 Fixes
- The speed readout (km/s) no longer shows up on the leaderboard, settings and credits screens.

## Update #4 – 19. 12. 2026 (v1.5.7) ✅ posted 19. 12. 05:41 – poslal Claude ručně přes vestavěný prohlížeč po Danielově „ano pošli“ (páteční úloha 18. 12. selhala); text = stats/discord_draft.md + v „Already in the works“ navíc žebříčky po obdobích a tlačítko Discord; ping @🔔 Update Ping. „Publikovat“ (rozeslání sledujícím) zatím nekliknuto – čeká na Daniela.
Sem zapisovat všechny změny ve hře od 27. 11. večer (anglicky, ve stejném stylu jako níže).

Pozn.: všechno z Update #4 výše je v demu v1.5.6 (3. 12. 2026 v 15:00, `Downloads\VOID_SURVIVORS_DEMO_v1.5.6.zip`) – i čas u černé díry, skok do budoucnosti a boss YOUR OTHER SELF se všemi vylepšeními. Předchozí demo v1.5.5 (29. 11. večer) mělo jen to, co přibylo do 29. 11. (včetně videa příchodu Seraphiela ve výběru hrdiny). Co přibude po 3. 12. 15:00, v demu ještě není – např. plynule zpomalený konec příchodu Seraphiela s jiskrami (5. 12.).

### 🐛 Fixes
- Seraphiel's cloak no longer flaps along with the wings – the side panels of the feathered skirt now hang naturally while the wings beat.
- The Lone Wanderer moves cleanly now: when he raises his arms or his legs trail behind him in flight, only the parts that really belong together move – the cloak strips next to his arms are no longer dragged along and stretched like rubber, his boots keep their shape, the rings around his forearms, neck and head move as one piece instead of tearing apart, and the gems on his body stay where they are.
- Saturn's rings now turn smoothly on the title screen – the rocks in the rings no longer stutter and jump as they orbit (the same goes for the shards circling the dead moon).

### 🌑 Gameplay
- New hero: KAGE'THAL, the Void Ronin – an alien samurai in a tattered robe with a void katana at his hip (5th hero, waiting in the full game). He fights with lightning quickdraws: he twists into the cut, rips the katana from its sheath and a violet arc slices through everything in front of him, then answers with a return cut before the blade slides back into its sheath. SPACE is his Void Cut: he dissolves into darkness, reappears a few metres further on, and a moment later the path behind him tears open in a violet rift that cuts down everything he passed through. He comes with his own story, quote and portrait in the hero select.
- Kage'thal now moves like a living warrior: he has a full skeleton – he breathes, glances around in the dark, his tattered robe ripples and trails behind him in flight, his legs drift and tuck before a dash, and in quiet moments he thumbs the guard of his sheathed katana or looks over his shoulder. In a quickdraw his whole torso twists into the cut, and the katana sits firmly in his hand and sweeps exactly along the violet arc. His dark copy, YOUR OTHER SELF, moves the same way.
- Kage'thal flies like a ninja: at speed he leans deep into the flight, he lays into his turns, crouches just before a Void Cut, lunges toward the enemy with every quickdraw, and when he stops he rocks forward and settles back into his hover.
- Kage'thal now really carries his katana: his first cut draws it from the scabbard at his hip, he keeps it in hand while the fight goes on, and once things calm down he flicks the blade clean and slides it slowly back into the scabbard with a soft violet glint.
- Kage'thal got a new body with free arms, and now he really uses his hands: his right hand grabs the hilt and pulls the katana out while his left hand tugs the scabbard back, he holds the blade in his fist through every cut (the blade always points along the violet arc), and to sheathe it he guides the tip into the scabbard mouth and pushes it in by hand. Once sheathed, the katana vanishes into the scabbard.
- Kage'thal's arms now move like real arms: his elbows bend like hinges and stay close to his body, the forearm turns smoothly with the wrist instead of twisting at the elbow, he grips the katana diagonally in his fist like a real swordsman, and his arms never snap or jump between poses. His blade also stays right on the violet arc even while he spins toward an enemy.
- Time bends around the Black Hole, just like in Interstellar: the closer you fly, the slower everything runs (down to half speed – the clock turns violet and shows the slowdown, e.g. "×0.6", and the world fades to grey). Fly away and the clock catches up: more time has passed outside than you lived through.
- Game modes: pick EASY, NORMAL, HARD or SILENT right above the PLAY button (the game remembers your choice). EASY gives weaker enemies, thinner waves and more health (but less stardust), HARD brings tougher, harder-hitting enemies and denser waves (and 50% more stardust). SILENT is something else entirely: after the first minute the stars slowly go out, and by minute 10 the universe is almost pitch black – you only see a small circle of light around your hero, and beyond it just the glowing eyes and shots of whatever is hunting you (50% more stardust). Every mode keeps its own records.
- Leap into the future: very rarely (once per run), diving into the Black Hole doesn't take you to the safe dimension – it spits you out 3 minutes later in a darker, redder universe. Enemies there are tougher and hit harder, but the cards are better (higher branch tiers and branch peaks show up far more often) and you get 3 extra rerolls. And waiting for you is a new boss – YOUR OTHER SELF, a dark copy of your own hero. Kill it and play on in that dimension.

### 🎨 Visuals
- Seraphiel's brand-new scythe: a gold-and-silver crescent blade veined with light, a feathered wing and a glowing sun emblem at its head, and silver ribbons tied to the shaft that flutter with every move.
- Seraphiel fights like a real scythe master: a battle stance with the scythe held diagonally across the body in both hands, blade raised over the right shoulder, elbows bending naturally. Both hands keep their grip on the shaft through every move – fingers closed around it in a real fist, wrists turning with the shaft – the scythe never cuts through Seraphiel's own body, and the power comes from the hips: attacks flow as a three-hit combo – a sweeping cut, a backhand return with the blade flipped, and a full 360° spin – while the wings pull back for the strike and flare open for balance. When hit, Seraphiel blocks with the shaft held across the chest and wraps the wings around the body like a shield. In flight Seraphiel leans the whole body into the real direction of travel – forwards, sideways or even backwards – pushes off into the first wingbeat, flares back with the legs swinging forward to brake, and the scythe trails low in one hand against the motion.
- The Lone Wanderer carries no weapon any more: he hurls the crystals of the ring orbiting him and forges new ones from dark matter – a dark stream flows from his hand, condenses into a black core, and a dark crystal grows out of it before it flares turquoise.
- YOUR OTHER SELF got a full glow-up: it now has your hero's real detailed model and textures, corrupted into dark obsidian with red veins of broken time pulsing up the body and a violet edge, while slices of its body flicker sideways as if time were tearing (worse in every phase). It moves like you do – the Knight's copy swings a red energy sword, the Angel's copy beats its wings and spreads its arms in the final phase, the Wanderer's palms blaze and Victor's copy aims both pistols when they fire. It leans into its flight, rears back before a lunge and hurls itself forward, leaves a trail of red sparks, and a red clock face with hands running backwards turns beneath it. It rises out of glowing shards when it arrives and burns away into them when it dies.
- YOUR OTHER SELF looks even more menacing: when it lunges it leaves a trail of see-through echoes of itself frozen in time, and from phase 2 these echoes chase it even when it stands still. Its clock is now a finely detailed dial with a counter-rotating ring of shards and a slow spiral at its heart, flaring up when it arrives or lunges. A dark void pool now lies beneath it instead of the red fog, its arrival hits with a shockwave and a burst of light, and when it dies it shatters into several echoes that fade away one by one.
- YOUR OTHER SELF is now a broken mirror: its body is polished glass split into shards, each one reflecting the stars at a slightly different angle and catching the light at its own moment, with red light pulsing through the cracks. Mirror shards circle around it (faster and wider every phase, pulled in tight before a lunge), every heavy hit knocks shards flying off its body, in the final phase the cracks break open so you can see right through it, and when it dies it explodes into a rain of glass.
- The broken mirror got even more polish: light splits into rainbow colors along the edges of its shards, every shard sparkles in its own color, and a bright streak of light sweeps across the glass every few seconds. Before it lunges, its orbiting shards snap into an arrowhead aimed at you, during the lunge they stream behind it like a comet tail, and when it dies its cracks blaze up across the whole body a moment before it bursts apart.
- YOUR OTHER SELF got a cleaner, calmer look so you can actually read the fight: its glass body is split into fewer, larger pieces with fine cracks and softer reflections, only six big shards circle it, its clock is now a thin, quiet dial, the extra sparks and drifting particles around it are gone, and its arrival, hits and death are punchier but less noisy.
- New hero select screen: the chosen hero now fills the whole screen with their own living background, and you switch heroes with the portrait icons at the bottom. The Lone Wanderer is the first with his own entrance – he drops from the sky into his ancient temple, lands in a burst of dust that shakes the camera, and stands there with his sash drifting. Seraphiel has an entrance too: a dark temple swarming with demons, a bolt of lightning strikes the altar, the angel rises from its light, the demons burn away, the temple turns to gold and the scythe is drawn – the motion eases into a calm battle pose, golden light pulsing softly and sparks rising around. The whole screen got a cleaner look too: a sleek info panel with segmented stat bars and ability tags, face portraits for switching heroes (or Q / E), one big glowing PLAY button, and the other menus tucked into a quiet link bar at the top.
- Seraphiel's hero select got a brand-new living scene: the angel stands with the new scythe in a ruined golden temple – rain falls through the light of a slowly turning halo, fire flickers in the golden braziers, sparks and gold dust drift upward, the wings and feathered skirt stir in the wind, and two angel statues keep watch from the sides. The light is now real: the glowing gate behind the angel and the fire in the braziers light the scene, the statues glow warm from the fire on one side and cold from the moonlight on the other, soft shadows fall across the wings and armour, and the wet floor shimmers with puddles that reflect the temple. The scene fades in from the dark and loops seamlessly.
- The Lone Wanderer got a brand-new living scene too: an ancient alien temple with a cracked sphere hanging in a beam of light, glowing runes carved into the floor, the walls and the stone gates, crystal pedestals throwing sparks upward and waterfalls pouring off floating islands in the distance. The Wanderer drops from the sky with his sash whipping in the wind, lands with a light crouch – a shockwave races across the platform, dust billows up, the runes flare and the camera shakes – then hovers there, gently swaying, with his crystals drifting around him, while rain falls on the wet stone and the rings around the sphere slowly turn. The entrance flows straight into a seamless loop.

Pozn.: nová scéna Seraphiela i nová scéna poutníka (přílet shora + smyčka) ve výběru hrdiny (6. 12. 2026) jsou v demu v1.5.7 (6. 12. 2026 ve 22:25, `Downloads\VOID_SURVIVORS_DEMO_v1.5.7.zip`), v demu v1.5.6 ještě nejsou.
- The Ancient Leviathan has a brand-new look: a jet-black armored serpent-dragon bristling with violet fins and spines, its veins pulsing with purple light. It now has a real skeleton – a rigid skull with a snapping lower jaw and a spine of vertebrae that bends joint by joint as it slithers and coils around you. Its body is bulkier, and its hitbox now matches what you see. The bestiary shows the new Leviathan too.
- The Ancient Leviathan now slithers like a real snake: its whole body sweeps in big S-curves behind a steady head, and it steers and speeds up with real weight. Its spine no longer stretches or snaps in tight turns – the body flows after the head in one smooth curve. Its skin now bends smoothly too: no more creases, folds or twisted patches at the joints – the thick front of its body sweeps in wide, heavy arcs while the slim tail whips more tightly. The Leviathan now moves smoothly and fast with no jerks or teleporting body parts: its head carves wide, sweeping turns that the whole body follows, so circling around you looks like a real giant serpent instead of a snapping chain. Its lunge and cobra bite now strike in front of its head, and the constrictor coil starts right where it's heading and closes in on you. Its 3D model is also much lighter now (same look up close), so the Leviathan fight runs at a steady frame rate instead of dipping. The Leviathan also feels more alive: its tail sways and trails purple stardust, its fins ripple faster when it speeds up, and its head keeps glancing at you while it circles. New attack - Scale Volley: a glowing band races from its head to its tail and every part of the body it passes fires scales out to both sides (every segment in phase 3).
- New Leviathan attack – COBRA: instead of diving under the battlefield, it now rears its head high like a cobra, locks onto you and strikes down where a circle lights up. In phase 2 it strikes twice in a row. Its jaws stay shut while it hunts and only gape open when it lunges, bursts up from below, breathes fire or spits orbs – then snap shut.

## Update #3 – 27. 11. 2026 ✅ posted 27. 11. 22:09 + Publikováno – bez čísla verze (demo v1.5.4 zatím neexistuje, poslední build je v1.5.3 z 18. 11. a tyhle novinky jsou jen ve zdrojové hře; Daniel schválil text bez verze). Posláno ručně přes vestavěný prohlížeč po Danielově „vydej další update“; Discord byl odhlášený, Daniel se přihlásil sám.
Přenos z Update #2: v Discordu jsme je jen naznačili v sekci „🔜 Already in the works“ – až budou v novém demu (v1.5.4+), oznámit je pořádně:
- The Observer: three new special attacks (Tentacles from the Deep, Lash, Gaze of the Void) + creepier look (tentacles, twitching pupil, eyelid, slime, bloodshot weeping eye).
- ~~The Mothership moves like a real UFO + glow-up~~ – nahrazeno: loď teď létá jako stíhačka a má nový vzhled, viz body o mateřské lodi níže.

Pozn.: nic o mateřské lodi níže není v demu v1.5.3 (jen ve zdrojové hře: nová loď a neviditelnost od 18.–19. 11., vzhled podle atlasu a let stíhačky od 23. 11.).
Pozn. 2: ani vylepšená grafika hrdinů (bod „Heroes glow-up“ ve Visuals, od 24. 11.) ani opravy překladů („MEZERNÍK“ a stromy/bestiář/obchod, Fixes, 24. 11.) nejsou v demu v1.5.3 – jen ve zdrojové hře.
Pozn. 3: ani pevná tělesa (body „No more flying through space objects“ v Gameplay, od 24. 11.) nejsou v demu v1.5.3 – jen ve zdrojové hře.
Pozn. 4: ani nový vzhled Seraphiela (bod „Seraphiel reborn“ ve Visuals, od 24. 11.) není v demu v1.5.3 – jen ve zdrojové hře.
Pozn. 5: ani nový model poutníka (bod „Lone Wanderer reborn“ ve Visuals, od 25. 11.) není v demu v1.5.3 – jen ve zdrojové hře.

### 🐛 Fixes
- The dash key in the ability readout (top left) now shows in your language – e.g. "[SPACE]" instead of the Czech "[MEZERNÍK]".
- More translation fixes: the bonus lines in the skill trees (e.g. "Cooldown: chain lightning −15 %"), the perk list on the Trees screen, "undiscovered" in the Bestiary and "MAXIMUM" in the Star Forge shop no longer show Czech words in English, German, Spanish or Russian.

### 🌑 Gameplay
- The Mothership now flies like a fighter jet: always nose-first, easing into and banking hard through its turns as it circles you at high speed – slowing in tight turns, speeding up on the straights, rising and dipping as it flies. Every few seconds it peels away, swings round and swoops low past right beside you. It only hurts you with its shots and with attacks marked on the ground.
- The Mothership flies real fighter-pilot manoeuvres: it turns around with an Immelmann (half loop up, half roll) or a Split-S (half roll, half loop down), does a barrel roll and jinks from side to side as it screams past you, climbs into a high yo-yo when it's about to overshoot and dives into a low yo-yo to catch up, and when you hit it hard it breaks away in a hard turn, firing decoy flares. Between ramming and bombing runs it zooms up and comes back down at you from above (boom and zoom).
- The Mothership fires on the move: salvos from its wingtips aimed where you're heading, spinning laser spirals from its belly, and double or triple rings of lasers.
- Mothership attacks got nastier: the ram is now a series of strafing runs (it pulls away to build up a run, turns its nose on you, a red lane lights up, it blasts down it spraying lasers from its wingtips to both sides, then loops back for more), the bombing run is a real flyover – you can see the bombs fall from its belly exactly where it passes (twice from phase 2) – and the rift jump is one smooth dive: it flies straight into a rift, bursts out of another, dive-bombs you and skims on past (from phase 2 the impact also sends out a ring of lasers).
- New Mothership attack – Encirclement: it whips around you in a tight circle, drops a ring of bombs with one gap, then strikes the centre. Get out through the gap!
- New Mothership attack – Cloak: the ship fades out until only a faint ripple in the air betrays it, stalks around you unseen, then a red circle marks the ground under you and it decloaks right above you and strikes. From phase 2 it strikes twice in a row.
- Mothership Last Stand: no more tractor beam – it goes berserk instead, flying faster, firing and attacking more often.
- No more flying through space objects! Stars, planets, the Station Wreck, asteroids, the Magnetar, the Comet and the Dead Leviathan's skull and spine are now solid – and crashing into them has consequences:
  - Stars (the Red Sun, the Dying Star and the star that lives out its whole life) scorch you: a heavy hit, you keep burning for a few seconds and the heat throws you back. "TOO CLOSE TO THE STAR!" flashes on screen when you get near.
  - Saturn and the Dead World bounce you off with a jolt and a bit of damage. Asteroids knock you back.
  - The Station Wreck is a metal wall – just bump into it to grab its loot.
  - Touch the Magnetar's core and an electric shock hurls you away.
  - Fly into the heart of the White Hole and it shoots you out at huge speed, spitting out crystals.
  - The Comet's core knocks you aside – you still get its speed boost.
  - Enemies can still pass straight through them – only you have to steer around.

### 🎨 Visuals
- Brand-new Mothership: a huge alien void manta with a long spear-like nose, sickle-shaped wings swept back and a dark glass cockpit dome at its rear. Its dark metal hull catches the starlight as it banks, violet light strips run along its wings, nose and spine with pulses of light flowing through them, a thruster flame burns behind the cockpit (longer when it boosts), strobe lights blink on its wingtips, glowing trails stream from them, and it leaves violet ghostly afterimages when it speeds past.
- The odd beam of light under the Mothership is gone.
- Heroes glow-up: Seraphiel, the Lone Wanderer and Victor Hale now keep their true colours from every angle – no more fading into a dark smudge whenever they turn away from the starlight. They have more body from the side, their outlines stay crisp in the middle of the horde instead of shimmering, and a soft rim of light makes them easy to spot.
- Seraphiel reborn: the fallen angel has a brand-new, fully detailed model – black armour traced with gold filigree, long silver-white hair and a tattered skirt of feathers – and huge new wings layered with real feathers, gold along their edges. The scythe got a makeover too: a longer black blade with a gold spine and a glowing edge, a small back blade, a black shaft wound with gold, and a glowing sun emblem at its head.
- Seraphiel now reaps like a real scythe fighter: both hands on the shaft, a quick wind-up behind the shoulder, the hips and torso twist into the swing, the blade sweeps flat around the body towards the enemy and follows through, and the wings pull back for the strike and flare open for balance afterwards.
- Seraphiel flies like a real bird now: fast, full downstrokes with the wings spread wide and slower upstrokes with the wingtips folded in. Hard, quick beats when taking off and speeding up, gliding at full speed with a couple of beats now and then, a few strong beats to brake, and slow, steady wingbeats when hovering in place. Every downstroke lifts the body a little, and in flight Seraphiel leans forward into the direction of travel.
- Lone Wanderer reborn: the alien has a brand-new, fully detailed model – a slender grey body of dark plated armour, a ragged white sash, glowing turquoise crystals and beaded orbit chains circling the body. The crystals bob and glow, the sash drifts in zero gravity, and the hands still reach out to fire crystals.

## Update #2 – 21. 11. 2026 (v1.5.3) ✅ posted 21. 11. 21:01 + Publikováno (pozdě: páteční automatický běh se nespustil – počítač nebyl v 17:52 dostupný, úloha je pozastavená „device_absent“; posláno ručně přes vestavěný prohlížeč po Danielově schválení textu)
Pozn.: všechno níže je v demu v1.5.3 (18. 11. 2026, `Downloads\VOID_SURVIVORS_DEMO_v1.5.3.zip` na Danielově PC). Co přibude do zdrojové hry po 18. 11., v tomhle demu není – u takových bodů to poznamenat.
Pozn. 2: NENÍ v demu v1.5.3 (jen ve zdrojové hře od 18. 11. odpoledne): oba body o Pozorovateli (Gameplay: tři nové útoky; Visuals: chapadla, zornice, víčko, aura) a oba body o mateřské lodi jako UFO (Gameplay: let jako UFO, fázové skoky; Visuals: obíhající světla, duhový kov, dozvuky). V demu v1.5.3 loď ještě krouží přídí napřed.

### 🐛 Fixes
- Titan phase announcements (Leviathan, the Observer, the Star Devourer) now show in your language instead of Czech.
- Elite enemy tags (Explosive, Splitting, Phantom, Healing, Hastening, Giant) now show in your language instead of Czech – in combat and in the Bestiary.

### 🌑 Gameplay
- The Mothership now bursts out of a huge slanted rift, climbs high and crashes down on you – get out of the red circle.
- New Mothership attacks: a ramming charge down a red lane, a carpet-bombing run, and a rift jump that ends in another crash landing.
- Gravity slingshot: swing sideways past a massive body (black hole, stars, Saturn, the Quasar...) and its gravity flings you up to 2.6x faster, so you can race across the map. The boost fades over about half a minute.
- The horde keeps up: enemies speed up when you slingshot, and stragglers left far behind re-emerge ahead of you.
- New small speed readout in km/s under the kill counter (can be turned off in Graphics settings).
- Enemies hit harder and take more punishment: +50% health (and it grows faster as the run goes on), +30% damage from touch and projectiles. Bosses have +25% health.
- Health, healing and lifesteal cards now show up about three times less often – survival has to be earned.
- The Dying Star now lives its whole life, over and over: a healing protostar, a blue supergiant that burns enemies, a swelling red supergiant that burns you too, an unstable star hurling flares into red circles – then the 9-second countdown, the supernova, and a glowing remnant full of crystals from which the next star is born. The edge-of-screen marker tells you which phase it is in.
- The Observer has three new special attacks, each marked on the ground first: Tentacles from the Deep (rows of red circles race toward you and a tentacle bursts out of each one), Lash (it rears back one of its own tentacles and slams it down a red strip) and Gaze of the Void (the eye shuts, then a red wave rolls out from it – only the bright gaps are safe). It never uses the same special twice in a row.
- The Mothership now moves like a real UFO: it hangs in place, then darts to a new spot with no inertia and stops dead, its hull rocking from the sudden halt. Sometimes it phases out in glitching slices and reappears somewhere else around you. It fires its laser salvos and launches swarms only once it has stopped, and it can't hurt you by touch mid-dart. In its last stand it calms down and drags you in with its beam.

### 🎨 Visuals
- Robot invasion redesigned – the robots are now battered war machines: scorched bone-white armour with plates torn off, a black frame underneath and seams that glow red-hot.
- New robot shapes: the Drone is a bladed fighter with scythe wings, pincer jaws and a red triangular eye; the Spider has eight high hooked legs, fangs, a spiked glowing spine and a cluster of eyes; the Laser Warden is a horned sniper with claws, spikes and a long bayonet rifle.
- The Laser Warden now keeps its rifle aimed at you – its visor and muzzle light up right before it fires.
- The Mothership is now a long angular cruiser with jaw-like prongs on its bow, spines along the hull and red rings that stare up at you like slit-pupil eyes.
- Robots now move like real machines: Spiders rear up when they get close, Drones bank into turns, and Laser Wardens kick back after every shot.
- Laser Wardens paint a red targeting beam on you while they charge – you can see exactly who is about to fire.
- Robots show their damage: armour plates fall off and short-circuits flash across the hull. Destroyed robots keel over, glow red-hot and break apart.
- Sharper robot armour: bevelled plates, rivets, scratches, scorch marks and blood-red war paint – every robot is worn differently.
- The Mothership got engine flames and jaws that open when it releases a swarm, and it visibly falls apart as you tear it down. Robot explosions are now red instead of green.
- The invasion gate is no longer a green hexagon. Space now cracks and tears open into a burning red rift – and the robots fly out of it instead of just appearing.
- The Robot Invasion and Mothership warnings now glow red to match the robots.
- Mothership glow-up: waves of light race around a ring of lamps along its hull, its alien metal shimmers with an oily rainbow sheen, a scan line sweeps the hull, its engines flare when it darts, and it leaves red ghostly afterimages behind.
- Spiders and Laser Wardens no longer run across empty space – they fly on thrusters, legs trailing behind them.
- Enemies dragged into the Black Hole are now spaghettified – they stretch into glowing threads as they fall in. Shadows near the hole no longer vanish in the glare of its disc.
- The Observer is far creepier: long tentacles writhe around it and reach for you, its slit pupil twitches as it tracks you, its eyelid flinches, its flesh glistens with slime and a dark aura hangs behind it. In later phases the eye goes bloodshot and weeps blood. It now turns toward you, so you can actually look it in the eye.

## Update #1 – 14. 11. 2026 (v1.5.0) ✅ posted (pozdě: páteční automatický běh selhal na vyčerpaném limitu, posláno ručně v sobotu 01:19)

### ⚙️ New
- GRAPHICS settings menu – presets (Low → Ultra), render scale (FSR), anti-aliasing, shadows and FPS cap. Tune the game for your own PC.
- FPS counter – press F3 in game.

### 🚀 Performance
- Big optimization pass – smoother gameplay with 250+ enemies on screen.
- No more stutter when a titan spawns.
- Faster hero selection screen.
- Lower GPU usage in menus.
- FPS is now capped at 60 by default, so your PC stays smooth while you play (change it in GRAPHICS).

### 🌑 Gameplay
- "The Dark Closes In" now escalates – every phase brings more enemies, tougher enemy types, more HP and (from phase 4) a double ring.
- After minute 30 the dark no longer sends a ring – it summons one of the three great titans (Leviathan, the Observer or the Star Devourer), each one stronger than the last.

### ⚔️ Balance
- Bosses and titans are much tougher (around +60% HP) – Leviathan, the Eye and the Devourer won't melt anymore.

### 🎨 Visuals
- Space objects rebuilt: Saturn (storms, polar hexagon, detailed rings), the White Hole (matter fountain and spiral), the Dying Star (boiling surface), the Dead World (molten impact sea), the Nebula (filaments, dust lanes, newborn stars) and the Comet (glowing coma).
- Stars now erupt – flares burst across their surface and plasma arcs rise from the edge.
- Reworked Alien hero – less shiny, better proportions, smoother movement.
- Reworked Angel hero – better proportions, smoother wings and cloth.

# Flipper Field Kit

*What a Flipper Zero can do for the station, what to order, and what needs a ruling first.*

> **Status: proposal, not adopted.** Nothing here has a row in [DECISIONS.md](DECISIONS.md).
> Written 2026-12-04 against commit `790c155`. Nothing has been tried on hardware; the last
> section says which facts were read from a source and which are still assumptions.

## The short version

- The Flipper cannot hear or think. It has no microphone, no Wi-Fi and about 256 KB of RAM, so
  the Pi stays the museum. The Flipper is a handset, a remote and a bench tool.
- The decision register already rules on two of the obvious ideas. D5 keeps the frame silent and
  D10 kills companion surfaces a solo maintainer must feed. Every build below is checked against
  the register.
- The best build costs nothing and works today: the collage already answers to arrow keys and
  digits, so a Flipper paired as a Bluetooth keyboard is a finished remote.
- The first parcel is small. See [Parts to order](#parts-to-order).

## Three things that shape every build

1. **No ears, no brain, no network.** Everything in the repo speaks HTTP and the Flipper has no
   network stack. How a detection crosses that gap decides the parts list.
2. **The register rules first.** [DECISIONS.md](DECISIONS.md) exists so that "nothing dead
   resurfaces in the next ideation pass". A build that lives outside the repo, or adds nothing to
   it, passes D10 by construction. One that adds an input or a data source to the repo needs a new
   row before any code.
3. **The live install is one box.** The frame Pi is the station Pi, a Pi 5, and its 40-pin header
   sits behind the e-ink panel. Any build that needs a GPIO pin has to say how it reaches one.

## The builds

In the order I would do them.

### Tonight, no parts

#### 1. Sofa clicker for the wall screen

| | |
|---|---|
| **What** | Pair the Flipper as a Bluetooth keyboard with whatever shows the collage. Left and right step the time window, `1`–`6` switch tabs, `F` toggles frame mode. |
| **Why** | Those keys are already bound in `web/src/App.tsx` and `web/src/frame.ts`, so this works the moment the Flipper pairs. |
| **Think of it as** | The museum already has light switches. The Flipper is a hand that reaches them from the sofa. |
| **Parts** | None |
| **Effort** | 5 minutes |
| **Code lives** | Nowhere |
| **Register** | Clear. Adds no surface, so D10 is untouched. |
| **Overlooked** | Arrows are one press in the Flipper Remote app's Keynote mode. Digits and `F` need its on-screen keyboard, which is slower. This assumes the device driving the wall screen accepts a Bluetooth keyboard, which I have not confirmed. |

#### 2. The buzz test

| | |
|---|---|
| **What** | Plug the Flipper into the station over USB. A short script follows `/events` and fires the Flipper's own `vibro` and `led` commands when a bird is heard. |
| **Why** | It tells you whether a buzz in the pocket is a pleasure or a nuisance before you buy or write anything. |
| **Think of it as** | Taping a paper print to the wall before you buy the painting. |
| **Parts** | A USB-C data cable you already own |
| **Effort** | 20 minutes |
| **Code lives** | A throwaway script, outside the repo |
| **Register** | Clear. Nothing lands in the repo. |
| **Overlooked** | A station can log hundreds of detections a day. Run the test with the filter you could live with: first-ever species only, the same moment the collage calls an accession. The catalog at `/collage/species.json` carries the accession numbers needed to tell. |

#### 3. Keyboard-in-the-USB-port check

| | |
|---|---|
| **What** | Plug a keyboard, or the Flipper in BadUSB mode, into your own station. See whether it lands in a logged-in shell. |
| **Why** | The installer assumes passwordless sudo. If the console also logs in by itself, any USB keyboard is root on the box that holds the archive. |
| **Think of it as** | Trying your own back door before you go on holiday. |
| **Parts** | None |
| **Effort** | 5 minutes |
| **Code lives** | Nowhere |
| **Register** | Clear. D1 made the station LAN-open on purpose and that stays as it is. This checks the USB port only. |
| **Overlooked** | The fix, if you want one, is a single `raspi-config` setting, and it costs nothing in daily use because the station is administered over SSH. |

### First parcel

#### 4. Rescue console pigtail

| | |
|---|---|
| **What** | Leave a three-wire serial cable plugged into the Pi and tucked into the frame's cable tunnel. When the station drops off the network, the Flipper reads its console without the frame leaving the wall. |
| **Why** | The roadmap's north star is fewer silent failures. A headless Pi sealed behind a printed frame is silent by construction, and the roadmap already lists a DHCP pin fix and flaky mDNS. |
| **Think of it as** | A service hatch left in a wall you have just plastered. |
| **Parts** | JST-SH 3-pin cable, jumper wires |
| **Effort** | 10 minutes |
| **Code lives** | Nowhere, perhaps one config line |
| **Register** | Clear. It is a cable. |
| **Overlooked** | The Flipper's USB-UART bridge still needs a laptop on the far end. The UART Terminal app reads the console on the Flipper's own screen when there is no laptop. |

#### 5. Pocket pager

| | |
|---|---|
| **What** | A stamp-sized ESP32 rides on the Flipper's header. It joins Wi-Fi, follows `/events`, and hands one short line per event to a script on the Flipper, which shows the bird and vibrates. |
| **Why** | A new species arriving is the station's best moment, and today it reaches you as one phone notification among fifty. An object that stays quiet nearly all the time gives that moment its own channel. |
| **Think of it as** | A restaurant pager. It does one thing, so when it buzzes you know what it means. |
| **Parts** | Two ESP32-C3 SuperMini boards, jumper wires |
| **Effort** | A weekend |
| **Code lives** | Its own small repo, never this one |
| **Register** | Off-repo. D10 ruled out companions the maintainer must feed; this one reads the locked v1 `bird.detected` contract and adds nothing here. D5 is about the frame, so vibration is the default and any sound stays opt-in. |
| **Overlooked** | The honesty rule in `companions/README.md` applies. When the stream drops the screen says offline, and a quiet garden says listening. Develop against `birdcast.py --mock`, which emits a detection every four seconds with no Pi and no database. |

#### 6. Provenance tag on a printed plate

| | |
|---|---|
| **What** | An NFC sticker on the back of a printed plate carries its accession number, species, date and the export's hash as plain text. |
| **Why** | D12 says the first step toward selling anything is to print one plate for the house. D17 defines a verifiable specimen card. A tag lets the print carry its own label, readable by any phone. |
| **Think of it as** | The label on the back of a painting. |
| **Parts** | NTAG215 stickers |
| **Effort** | 30 minutes, once the export exists |
| **Code lives** | Nowhere yet |
| **Register** | Fits D17 and D12. Keeps D6 as long as the tag holds text and no public link. D17's hard rules carry over: no coordinates, and never the word "proof". |
| **Overlooked** | `voucher_export.py` is not in the tree yet, so this waits for it. The Flipper's part is to read the tag back and to emulate one before anything is stuck down. |

### After a ruling

Each of these changes what the repo is, so the register speaks first.

#### 7. Remote for the frame

| | |
|---|---|
| **What** | An infrared receiver on one spare GPIO. Four codes from the Flipper, or any TV remote, land on the same four windows as the panel's side buttons. |
| **Why** | The buttons sit on the edge of a wall-mounted panel and the frame README warns never to press the glass. A remote changes the window without a hand on the frame. |
| **Think of it as** | A TV remote for a painting. |
| **Parts** | 38 kHz IR receiver, jumper wires |
| **Effort** | Half a day plus review |
| **Code lives** | `frame/`, one issue and one pull request, reusing `views.write_view` |
| **Register** | Needs a ruling. It is a new input surface in the repo, which is what D10 guards against, and the Wall panel on the phone already switches views. The part costs about a dollar, so put it in the parcel and decide later. |
| **Overlooked** | The Flipper's real job is authoring. You hand-write four codes into an `.ir` file, so no donor remote is needed and nothing collides with the TV. |

#### 8. Weather beside the phenology

| | |
|---|---|
| **What** | Use the Flipper's Weather Station app to find which 433 MHz outdoor sensors are already audible at the window. Then a USB radio running `rtl_433` logs temperature and humidity next to the detections for good. |
| **Why** | `avian/catalog/phenology.py` knows when each species sings and nothing about the morning it sang in. Rain and cold explain most quiet days. |
| **Think of it as** | A ship's log writes the weather beside the position. A bird log without weather is half a log. |
| **Parts** | RTL-SDR dongle, and an outdoor sensor only if none is already in range |
| **Effort** | A weekend, then upkeep |
| **Code lives** | A new data source in the repo |
| **Register** | Needs a ruling. Every new sensor is a new way to fail silently, so it ships with a watchdog like `mic_watch.py` or it breaks the north star. A weather API gives most of this with no hardware, at the price of sending a rounded location off the LAN. |
| **Overlooked** | The sensor has to live outside and the Pi lives inside. That is why radio wins here over a sensor wired to the Pi. |

#### 9. The I-saw-it button

| | |
|---|---|
| **What** | One press when you actually see the bird. The press is stored as a timestamp in an append-only file, and a nightly job pairs it with the nearest detection. |
| **Why** | Every record is one model listening through one microphone, which is why D17 forbids calling a voucher proof. A witness press is the only path by which a record becomes more than that. Today confirmation exists per species (`confirmed_species_list.txt`), never per detection. |
| **Think of it as** | A witness signature beside the machine's entry in the ledger. |
| **Parts** | A 433 MHz push button, riding on the radio dongle from build 8 |
| **Effort** | Design first, then about a day |
| **Code lives** | A sidecar file and a join, in the repo |
| **Register** | Needs a ruling and a human design, because it changes what the collection claims. Storing a timestamp keeps `birds.db` read-only, and a stray press can add a junk line but can never alter a record. |
| **Overlooked** | The button rides on the dongle from the weather build, so the two decisions belong together. |

#### 10. Garden-range pager

| | |
|---|---|
| **What** | A CC1101 radio on the station sends a short packet on each accession. The Flipper's own Sub-GHz radio hears it with no Wi-Fi in between. |
| **Why** | Worth it only if the Wi-Fi pager proved worth carrying and the signal dies at the back door. |
| **Think of it as** | A baby monitor for the garden. |
| **Parts** | CC1101 433 MHz module, jumper wires |
| **Effort** | Several evenings |
| **Code lives** | Off-repo, plus a small daemon on the Pi |
| **Register** | Off-repo. Your region's transmit rules apply to the module on the Pi; the Flipper locks itself to legal bands and the module does not. |
| **Overlooked** | Matching the two radios' settings is the slow part. The e-ink panel already occupies the Pi's main SPI bus, so the module needs its own chip-select or the second bus. |

## Parts to order

PARTS_TABLE_PLACEHOLDER

## Four ways a detection reaches the Flipper

The station already publishes every detection as a `bird.detected` event on `/events`. Each row
is one way to carry that event the last few metres.

| Bridge | Range | Parts | Flipper-side code | Verdict |
|---|---|---|---|---|
| USB cable to the Pi | Desk only | None | None, the Pi drives the Flipper's command line | The buzz test |
| Bluetooth LE | One room | None | None, the Pi drives the Flipper's remote-control protocol | Pairing from a Pi not confirmed |
| ESP32 on the Flipper's serial pins | Wherever Wi-Fi reaches | One small board | A short script | **Recommended** |
| CC1101 radio on the Pi | Garden | One radio module | A custom radio app | Fiddly, and regional rules apply |

Only the ESP32 row keeps the Flipper untethered without adding a transmitter to the station.

## Wiring

WIRING_PLACEHOLDER

## What is usually overlooked

1. **The register comes before the idea.** The repo keeps a decision register so that dead ideas
   do not resurface. My first answer skipped it. The winning builds are the ones that add nothing
   the maintainer must feed.
2. **The best build needs no build.** The collage already answers to arrow keys and digits.
3. **Notification design beats hardware.** A pager that buzzes for every robin is switched off by
   day two. Decide what deserves a buzz first: accessions, and perhaps the first of each species
   per day.
4. **A four-dollar board is the cheapest network stack.** The Flipper cannot join Wi-Fi. A small
   ESP32 on its serial pins can, and it draws its power from the Flipper.
5. **The Flipper is scaffolding.** Use it to author codes, scout radio sensors and emulate tags.
   Then leave a cheap permanent part behind, so the feature survives the Flipper going back in a
   drawer.
6. **Input is worth more than output.** The station has many ways to show a bird and no way for a
   person to say they saw one.
7. **A radio button is a doorbell, not a key.** Infrared and 433 MHz presses carry no identity.
   Let them change a view or log a timestamp. Never let them spend the repaint budget or run a
   command.
8. **Every sensor needs its watchdog.** A weather feed that dies quietly breaks the roadmap's
   first rule. Count the watchdog as part of the build.
9. **The header is under the panel.** Know how you will reach a pin before ordering anything that
   needs one.
10. **Develop against the mock.** `birdcast.py --mock` needs no Pi and no database.

## Leave out

- **A speaker on the frame.** D5 is an invariant: no speaker hardware, ever.
- **The collage on the Flipper screen.** 128 × 64 pixels in one colour is the worst version of
  the station's best feature.
- **Tagging birds.** Researchers do read leg tags at feeders, and the Flipper reads low-frequency
  tags, but ringing or tagging wild birds requires a licence almost everywhere.
- **A public link on a tag.** D6 keeps the station private. Tags carry text.
- **The official Wi-Fi Devboard for the pager.** It is a debugging tool. A generic ESP32 does
  this job for a fraction of the price.
- **Any press that spends.** `regen.php` has a monthly budget. Nothing radio-controlled goes near
  it.

## Order of work

| When | What |
|---|---|
| Tonight | Pair the clicker. Run the buzz test for a day with accessions only. Try the USB port. |
| Same evening | Place the first parcel. If the buzz test annoyed you, drop the ESP32s and keep the rest. |
| While it ships | Write the pager's two halves against `birdcast.py --mock`, in a repo of their own. |
| Parcel day | Fit the console pigtail first: ten minutes, and it pays off on the worst day. Then the pager. |
| When ready | Write register rows for builds 7, 8 and 9. Each accepted row becomes one issue and one pull request. |
| Later | Tag the first printed plate once the voucher export lands. |

## Rulings this would need

Draft rows, in the register's own shape, for the owner to accept, change or reject.

| Proposed | Decision | Suggested status | Rationale · revisit trigger |
|---|---|---|---|
| D18 | Infrared input on the frame (four view codes) | OPEN | A new input surface against D10; the Wall panel already switches views. Accept only if hands-off view changes are actually missed. |
| D19 | Local weather beside detections | OPEN | New data source and a new silent-failure channel; needs a watchdog. Alternative: a weather API with a rounded location. |
| D20 | Per-detection witness press | OPEN | Changes what the collection claims; human design first. Append-only timestamps keep `birds.db` read-only. |
| D21 | Flipper pager | NO RULING NEEDED | Lives off-repo and reads only the locked event contract. Recorded here so it is not mistaken for a companion under D10. |

## What was checked and what was not

CONFIDENCE_PLACEHOLDER

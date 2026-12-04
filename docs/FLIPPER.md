# Flipper Field Kit

*What a Flipper Zero can do for the station, what to order, and what needs a ruling first.*

> **Status: proposal, not adopted.** Nothing here has a row in [DECISIONS.md](DECISIONS.md).
> Written 2026-12-04 against commit `790c155`. Nothing has been tried on hardware, and no code in
> this file has been run. The [last section](#what-was-checked-and-what-was-not) says which facts
> were read from a source and which are still assumptions.

## The short version

- The Flipper cannot hear or think. It has no microphone, no Wi-Fi and about 256 KB of RAM, so
  the Pi stays the museum. The Flipper is a handset, a remote and a bench tool.
- The decision register already rules on two of the obvious ideas. D5 keeps the frame silent and
  D10 kills companion surfaces a solo maintainer must feed. Every build below is checked against
  the register.
- The best build costs nothing and works today: the collage already answers to arrow keys and
  digits, so a Flipper paired as a Bluetooth keyboard is a finished remote.
- The first parcel is about $17–46 of small parts. See [Parts to order](#parts-to-order).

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

| # | Build | Parts | Effort | Code lives | Register |
|---|---|---|---|---|---|
| 1 | Sofa clicker for the wall screen | None | 5 min | Nowhere | Clear |
| 2 | The buzz test | USB cable you own | 20 min | Throwaway script, off-repo | Clear |
| 3 | Keyboard-in-the-USB-port check | None | 5 min | Nowhere | Clear |
| 4 | Rescue console pigtail | JST-SH cable, jumpers | 10 min | Nowhere | Clear |
| 5 | Pocket pager | Two ESP32-C3, jumpers | A weekend | Its own repo | Off-repo |
| 6 | Provenance tag on a printed plate | NTAG215 stickers | 30 min, after the export exists | Nowhere yet | Fits D17, D12 |
| 7 | Remote for the frame | IR receiver, Qwiic cable, jumpers | Half a day plus review | `frame/` | Needs a ruling |
| 8 | Weather beside the phenology | RTL-SDR, maybe a sensor | A weekend, then upkeep | New data source in the repo | Needs a ruling |
| 9 | The I-saw-it button | 433 MHz button, the RTL-SDR from 8 | Design first, then a day | Sidecar in the repo | Human design first |
| 10 | Garden-range pager | CC1101, the spare ESP32, jumpers | Several evenings | Off-repo | Your call: a transmitter |

### Tonight, no parts

#### 1. Sofa clicker for the wall screen

Pair the Flipper as a Bluetooth keyboard with whatever shows the collage. Left and right step the
time window, `1`–`6` switch tabs, `F` toggles frame mode.

- **Why.** Those keys are already bound in `web/src/App.tsx` and `web/src/frame.ts`, so this works
  the moment the Flipper pairs.
- **Think of it as.** The museum already has light switches. The Flipper is a hand that reaches
  them from the sofa.
- **Register.** Clear. Adds no surface anywhere, so D10 is untouched.
- **Overlooked.** Arrows are one press in the Flipper Remote app's Keynote mode, which is a
  presentation clicker. Digits and `F` need its on-screen keyboard, which is slower. This assumes
  the device driving the wall screen accepts a Bluetooth keyboard, which I have not confirmed.

#### 2. The buzz test

Plug the Flipper into the station over USB. A short script on the Pi follows `/events` and types
`vibro 1` and `led g 255` into the Flipper's serial command line when a bird is heard.

- **Why.** It tells you whether a buzz in the pocket is a pleasure or a nuisance before you buy or
  write anything.
- **Think of it as.** Taping a paper print to the wall before you buy the painting.
- **Register.** Clear. Nothing lands in the repo.
- **Overlooked.** A station can log hundreds of detections a day. Run the test with the filter you
  could live with: first-ever species only, the moment the collage calls an accession.
  `/collage/species.json` carries the accession numbers that tell you.

A starting point, not run. It buzzes once per species per run, which is close enough to judge the
feeling. The serial device name is the usual one for a Flipper on Linux and may differ.

```python
#!/usr/bin/env python3
"""Buzz test: one buzz per species per run. Needs pyserial. Throwaway, keep it out of the repo."""
import json, time, urllib.request
import serial

flipper = serial.Serial("/dev/ttyACM0", timeout=1)
seen = set()

def say(cmd):
    flipper.write((cmd + "\r").encode())
    time.sleep(0.05)

with urllib.request.urlopen("http://127.0.0.1/events") as stream:
    for raw in stream:
        line = raw.decode().strip()
        if not line.startswith("data:"):
            continue
        event = json.loads(line[5:])
        if event.get("type") != "bird.detected" or event["sci"] in seen:
            continue
        seen.add(event["sci"])
        say("led g 255"); say("vibro 1"); time.sleep(0.3); say("vibro 0"); say("led g 0")
```

#### 3. Keyboard-in-the-USB-port check

Plug a keyboard, or the Flipper in BadUSB mode, into your own station. See whether it lands in a
logged-in shell where `sudo` asks nothing.

- **Why.** Pi OS images set up before April 2026 ask no sudo password, upgrades keep that, and the
  console is reported to log itself in. If both hold on your box, any USB keyboard is root on the
  machine that holds the archive.
- **Think of it as.** Trying your own back door before you go on holiday.
- **Register.** Clear. D1 made the station LAN-open on purpose and that stays as it is. This
  checks the USB port only.
- **Overlooked.** The check without any hardware is
  `ls /etc/systemd/system/getty@tty1.service.d/autologin.conf`. The fix is one command,
  `sudo raspi-config nonint do_boot_behaviour B1`, and it costs nothing day to day because the
  station is run over SSH.

A side finding for the restore rehearsal: the main README says the installer "assumes passwordless
sudo (the Raspberry Pi OS Lite default)". Since Raspberry Pi OS 6.2 in April 2026 that is no longer
the default on a fresh install. I have not tested what the installer does when sudo asks for a
password.

### First parcel

#### 4. Rescue console pigtail

Leave a three-wire serial cable plugged into the Pi and tucked into the frame's cable tunnel. When
the station drops off the network, the Flipper reads its console without the frame leaving the
wall.

- **Why.** The roadmap's north star is fewer silent failures. A headless Pi sealed behind a
  printed frame is silent by construction, and the roadmap already lists a DHCP pin fix and flaky
  mDNS.
- **Think of it as.** A service hatch left in a wall you have just plastered.
- **Register.** Clear. It is a cable.
- **Overlooked.** The Flipper's USB-UART bridge still needs a laptop on the far end. The UART
  Terminal app reads the console on the Flipper's own screen when there is no laptop.

#### 5. Pocket pager

A stamp-sized ESP32 rides on the Flipper's header. It joins Wi-Fi, follows `/events`, and hands
one short line per event to a script on the Flipper, which shows the bird and vibrates.

- **Why.** A new species arriving is the station's best moment, and today it reaches you as one
  phone notification among fifty. An object that stays quiet nearly all the time gives that
  moment its own channel.
- **Think of it as.** A restaurant pager. It does one thing, so when it buzzes you know what it
  means.
- **Register.** Off-repo. D10 ruled out companions the maintainer must feed; this one reads the
  locked v1 `bird.detected` contract and adds nothing here. D5 is about the frame, yet the same
  spirit suits a pager: the script's alert call bundles light, vibration and a tone, so set the
  Flipper's volume to zero for a silent one.
- **Overlooked.** The Flipper runs JavaScript out of the box, so its half is about thirty lines
  and needs no compiler. The honesty rule in `companions/README.md` applies: when the stream
  drops the screen says offline, and a quiet garden says listening. Develop against
  `birdcast.py --mock`, which emits a detection every four seconds with no Pi and no database.

The Flipper half, assembled from the firmware's own documented examples and not run. Save it under
`/ext/apps/Scripts/` on the SD card.

```js
let serial = require("serial");
let notify = require("notification");
serial.setup("usart", 115200);          // pin 13 TX, pin 14 RX
while (1) {
    let line = serial.readln(1000);     // undefined on timeout
    if (line !== undefined) {
        print(line);                    // on-screen console
        notify.success();               // light + vibration + tone
    }
}
```

A line protocol small enough for both halves, as a suggestion: `A|48|Grey Wagtail|91|07:14` for an
accession, `H` as a heartbeat every minute, `X` when the stream is lost.

#### 6. Provenance tag on a printed plate

An NFC sticker on the back of a printed plate carries its accession number, species, date and the
export's hash as plain text.

- **Why.** D12 says the first step toward selling anything is to print one plate for the house.
  D17 defines a verifiable specimen card. A tag lets the print carry its own label, readable by
  any phone.
- **Think of it as.** The label on the back of a painting.
- **Register.** Fits D17 and D12. Keeps D6 as long as the tag holds text and no public link. D17's
  hard rules carry over: no coordinates, and never the word "proof".
- **Overlooked.** `voucher_export.py` is not in the tree yet, so this waits for it. Stock firmware
  has no editor for tag text, so a phone writes the sticker. The Flipper reads it back, emulates
  one before anything is stuck down, and can clone a finished tag onto a blank of the same type.

### After a ruling

These change what the repo is, or add a transmitter, so a decision comes first.

#### 7. Remote for the frame

An infrared receiver on one spare GPIO. Four codes from the Flipper, or any TV remote, land on the
same four windows as the panel's side buttons.

- **Why.** The buttons sit on the edge of a wall-mounted panel and the frame README warns never to
  press the glass. A remote changes the window without a hand on the frame.
- **Think of it as.** A TV remote for a painting.
- **Register.** Needs a ruling. It is a new input surface in the repo, which is what D10 guards
  against, and the Wall panel on the phone already switches views. The parts cost a few dollars,
  so put them in the parcel and decide later.
- **Overlooked.** The Flipper's real job is authoring: you hand-write four codes into an `.ir`
  file, so no donor remote is needed and nothing collides with the TV. Map them to keys that type
  nothing, because ordinary key codes from a remote also reach the Pi's console.

The remote, saved as `/ext/infrared/BirdFrame.ir` on the Flipper. The format is from the firmware
documentation; the address and commands are my choice.

```
Filetype: IR signals file
Version: 1
#
name: Now
type: parsed
protocol: NEC
address: 42 00 00 00
command: 01 00 00 00
#
name: Today
type: parsed
protocol: NEC
address: 42 00 00 00
command: 02 00 00 00
#
name: Week
type: parsed
protocol: NEC
address: 42 00 00 00
command: 03 00 00 00
#
name: All
type: parsed
protocol: NEC
address: 42 00 00 00
command: 04 00 00 00
```

The Pi side is `dtoverlay=gpio-ir,gpio_pin=18` in `/boot/firmware/config.txt`, then a keymap in
`/etc/rc_keymaps/birdframe.toml`. The scancodes below are what I expect for that address; press
each button under `sudo ir-keytable -c -p nec -t` and use what it prints.

```toml
[[protocols]]
name = "birdframe"
protocol = "nec"
variant = "nec"
[protocols.scancodes]
0x4201 = "KEY_PROG1"
0x4202 = "KEY_PROG2"
0x4203 = "KEY_PROG3"
0x4204 = "KEY_PROG4"
```

The listener would read the `gpio_ir_recv` input device and call the same `views.write_view` the
buttons call. That is the part that needs the ruling, an issue and a pull request.

#### 8. Weather beside the phenology

Use the Flipper's Weather Station app to find which 433 MHz outdoor sensors are already audible at
the window. Then a USB radio running `rtl_433` logs temperature and humidity next to the
detections for good.

- **Why.** `avian/catalog/phenology.py` knows when each species sings and nothing about the
  morning it sang in. Rain and cold explain most quiet days.
- **Think of it as.** A ship's log writes the weather beside the position. A bird log without
  weather is half a log.
- **Register.** Needs a ruling. Every new sensor is a new way to fail silently, so it ships with a
  watchdog like `mic_watch.py` or it breaks the north star. A weather API gives most of this with
  no hardware, at the price of sending a rounded location off the LAN.
- **Overlooked.** The sensor has to live outside and the Pi lives inside, which is why radio wins
  over a sensor wired to the Pi. The Flipper app and `rtl_433` share several decoders, so what the
  Flipper hears, the dongle will too.

#### 9. The I-saw-it button

One press when you actually see the bird. The press is stored as a timestamp in an append-only
file, and a nightly job pairs it with the nearest detection.

- **Why.** Every record is one model listening through one microphone, which is why D17 forbids
  calling a voucher proof. A witness press is the only path by which a record becomes more than
  that. Today confirmation exists per species (`confirmed_species_list.txt`), never per detection.
- **Think of it as.** A witness signature beside the machine's entry in the ledger.
- **Register.** Needs a ruling and a human design, because it changes what the collection claims.
  Storing a timestamp keeps `birds.db` read-only, and a stray press can add a junk line but can
  never alter a record.
- **Overlooked.** These buttons send a fixed code that anyone nearby can replay, which is fine for
  a timestamp and for nothing more. The button rides on the radio dongle from build 8, so the two
  decisions belong together.

#### 10. Garden-range pager

The spare ESP32 gets a CC1101 radio and a shelf by the garden door. It follows `/events` over
Wi-Fi and re-sends each accession as a short packet that the Flipper's own Sub-GHz radio hears.

- **Why.** Worth it only if the Wi-Fi pager proved worth carrying and the signal dies at the back
  door.
- **Think of it as.** A baby monitor for the garden.
- **Register.** Off-repo, and the station is not touched. It does put a transmitter in the house,
  so it is your call. Europe allows 10 mW at up to 10% duty in the 433 MHz band, which a few
  packets a day never approach. In the US that band is far stricter for automatic data and
  915 MHz, with a different module, is the legal route. The Flipper limits itself by region and
  the module does not.
- **Overlooked.** The Flipper's packet radio uses fixed settings (GFSK, 9.99 kBaud, sync word
  `46 4C`) that an open ESP32 project already mirrors, so the recipe exists. This build needs a
  compiled Flipper app, because the JavaScript engine has no radio module, and the receiver will
  not start on a frequency the Flipper may not transmit on.

## Parts to order

Street-price ranges gathered on 2026-12-04, before shipping and tax. None was checked on a live
store page. Most of these parts cost less than their postage, so order them as one parcel.

### First parcel: builds 4, 5 and 6 — about $17–46

| Part | For | Price | Search for |
|---|---|---|---|
| JST-SH 3-pin to Dupont cable, 1.0 mm pitch | 4 | $1–6 | `JST-SH 1.0mm 3-pin to dupont cable Raspberry Pi 5 debug UART` |
| Dupont jumper wires, mixed kit, 20 cm | 4, 5, 7, 10 | $4–12 | `dupont jumper wire kit 120 pcs` |
| ESP32-C3 SuperMini, two | 5, and the spare for 10 | $5–14 | `ESP32-C3 SuperMini` |
| NTAG215 stickers, 25 mm, pack of 50 | 6 | $7–14 | `NTAG215 sticker 25mm` |

### Worth adding to the same parcel: build 7 — about $2–9 more

| Part | For | Price | Search for |
|---|---|---|---|
| IR receiver, 38 kHz: TSOP38238, or a strip of VS1838B | 7 | $1–5 | `TSOP38238` |
| Qwiic / STEMMA QT to Dupont cable (JST-SH 4-pin) | 7 | $1–4 | `Qwiic STEMMA QT JST-SH 4-pin to dupont female cable` |

### Only after a ruling: builds 8, 9 and 10

| Part | For | Price | Search for |
|---|---|---|---|
| RTL-SDR Blog V3 with dipole antenna kit | 8, 9 | $35–48 | `RTL-SDR Blog V3 dipole antenna kit` |
| 433 MHz outdoor temperature and humidity sensor | 8 | $10–20 | `LaCrosse TX141TH-Bv2` |
| 433 MHz EV1527 one-button remote | 9 | $2–6 | `EV1527 433MHz one button remote` |
| CC1101 433 MHz module with antenna, Ebyte E07-M1101D-SMA | 10 | $3–12 | `E07-M1101D-SMA` |

Notes on the choices:

- **Two ESP32s.** One rides on the Flipper. The spare becomes the garden relay, or meets the
  soldering iron.
- **RTL-SDR V3, not V4.** The V4 is reported discontinued. Its successor, the V4L, needs the
  maker's own drivers, so the V3 is the low-friction choice.
- **Buy a sensor only if the Flipper hears none.** Nexus-type sensors, the LaCrosse TX141TH-Bv2
  and the AcuRite 592TXR are read by both the Flipper's app and `rtl_433`.
- **NTAG stickers fail on metal.** Paper or wood only, unless the listing says anti-metal.
- **The CC1101 listed is the European-band module.** A US build needs a 915 MHz one instead.

## Four ways a detection reaches the Flipper

The station already publishes every detection as a `bird.detected` event on `/events`. Each row
is one way to carry that event the last few metres.

| Bridge | Range | Parts | Flipper-side code | Verdict |
|---|---|---|---|---|
| USB cable to the Pi | Desk only | None | None, the Pi types into the Flipper's command line | The buzz test |
| Bluetooth LE | One room | None | None, the Pi drives the Flipper's remote-control protocol | Community code only, and it locks out the clicker and the phone app |
| ESP32 on the Flipper's serial pins | Wherever Wi-Fi reaches | One small board | A thirty-line script | **Recommended** |
| Second ESP32 with a CC1101 radio | Garden | Two small boards | A compiled radio app | Fiddly, and regional rules apply |

The ESP32 row is the only untethered one that adds no transmitter.

## Wiring

Flipper pin numbers are the ones printed beside its header. Pi pins are BCM numbers.

**Pager backpack: Flipper to ESP32-C3 SuperMini.** Power comes from the Flipper.

| Flipper pin | ESP32-C3 |
|---|---|
| 9 · 3V3 | 3V3 |
| 8 or 11 · GND | GND |
| 13 · TX | GPIO 20 (RX) |
| 14 · RX | GPIO 21 (TX) |

TX always goes to RX, and both sides are 3.3 V logic. The Flipper script claims the serial pins by
itself. The 3V3 pin is reported to switch off briefly when the SD card mounts, so expect the board
to restart then. The C3 pin numbers are from memory; check them against the card that comes with
the board.

**Rescue console: Flipper to the Pi 5 debug port,** through the JST-SH cable.

| Flipper pin | Pi 5 debug port |
|---|---|
| 13 · TX | RX |
| 14 · RX | TX |
| 8 or 11 · GND | GND |

Three wires only, 115200 baud. Never join the two power rails. Check the cable's wire order
against the Pi documentation, and on the Flipper set Expansion Modules to None first so nothing
else listens on those pins. On a Zero 2 W frame the same console is on BCM 14 and 15.

**Frame remote: IR receiver to the Pi that drives the panel.**

| TSOP38238 | Pi |
|---|---|
| OUT | BCM 18 (pin 12) |
| VS | 3V3 |
| GND | GND |

BCM 18 is the infrared overlay's default. Behind the 13.3-inch panel BCM 4, 12, 14, 15, 18, 19,
20, 21 and 23 are unused. A forum post says a connector on the back of the panel brings out 4, 14,
15 and 18, and the Qw/ST socket supplies 3V3 and ground. Leg order differs between receiver
models, so read the datasheet of the one you bought.

**Garden relay: CC1101 module to the spare ESP32.**

| CC1101 | ESP32 |
|---|---|
| VCC | 3V3, never 5 V |
| GND | GND |
| SCK / MOSI / MISO / CSN | Four pins named in the sketch |
| GDO0 | One more free pin |

More than 3.6 V destroys the module. Nothing is wired to the station, so the panel's SPI bus is
left alone.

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
7. **A radio button is a doorbell, not a key.** Infrared and 433 MHz presses carry no identity
   and can be replayed. Let them change a view or log a timestamp. Never let them spend the
   repaint budget or run a command.
8. **Every sensor needs its watchdog.** A weather feed that dies quietly breaks the roadmap's
   first rule. Count the watchdog as part of the build.
9. **The header is under the panel.** Nine pins are unused, and four of them are reported to come
   out on a rear connector, including the one the infrared driver expects.
10. **A frozen platform is a stable target.** Flipper Devices reportedly moved the Zero's firmware
    to maintenance in July 2026. A script written against it now is unlikely to be broken by an
    update, which suits a maintainer with no time to feed companions.

## Leave out

- **A speaker on the frame.** D5 is an invariant: no speaker hardware, ever.
- **Birdsong on the Flipper's speaker.** It is reported to stop near 2.5 kHz and most songbirds
  sing above that, so any ringtone would be a transposed caricature.
- **The collage on the Flipper screen.** 128 × 64 pixels in one colour is the worst version of
  the station's best feature.
- **Tagging birds.** Researchers do read leg tags at feeders, and the Flipper reads animal
  microchips, but ringing or tagging wild birds requires a licence almost everywhere.
- **A public link on a tag.** D6 keeps the station private. Tags carry text.
- **The official Wi-Fi Devboard for the pager.** It is sold as a debugging tool at about $35. A
  generic ESP32 does this job for a tenth of that.
- **Bluetooth as the pager's bridge.** The Flipper holds one Bluetooth connection at a time, so a
  Pi feeding it would lock out the clicker and the phone app.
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

Draft rows in the register's own shape, for the owner to accept, change or reject. The IDs are
placeholders.

| Proposed | Decision | Suggested status | Rationale · revisit trigger |
|---|---|---|---|
| D18 | Infrared input on the frame (four view codes) | OPEN | A new input surface against D10; the Wall panel already switches views. Accept only if hands-off view changes are actually missed. |
| D19 | Local weather beside detections | OPEN | New data source and a new silent-failure channel; needs a watchdog. Alternative: a weather API with a rounded location. |
| D20 | Per-detection witness press | OPEN | Changes what the collection claims; human design first. Append-only timestamps keep `birds.db` read-only. |
| D21 | Flipper pager, Wi-Fi and radio | NO RULING NEEDED FOR WI-FI | Lives off-repo and reads only the locked event contract. Recorded so it is not mistaken for a companion under D10. The radio relay adds a transmitter and is the owner's call. |

## If you meant the Flipper One

Everything above assumes a Flipper Zero. The One is a different machine. As reported in November
2026 it is a Linux computer with Wi-Fi, on Kickstarter at $399 until 17 December 2026, shipping
from summer 2027, and it has no Sub-GHz, NFC or RFID. It could run parts of the station itself
and could do none of the radio, tag or infrared builds here. I could not open the campaign page,
so check its terms before pledging.

## What was checked and what was not

**Read in the repo on 2026-12-04**

- Keys `1`–`6` and the arrow keys are bound in `web/src/App.tsx`; `F` and `Esc` belong to frame
  mode in `web/src/frame.ts`.
- The four frame buttons write `~/.birdframe/view.json` through `views.write_view`.
- The event contract is versioned and marked locked in `avian/realtime/README.md`.
- D1, D5, D6, D10, D12 and D17 read as quoted, and the live install is one box on a Pi 5.
- No file named for a voucher export exists in the tree.

**Read in a primary source on 2026-12-04**

- Flipper firmware 1.5.1 source: pins 13 and 14 are the default serial port; the JavaScript engine
  has serial, notification and screen modules and no radio or infrared module.
- Same source: `vibro` and `led` are built-in commands, the `.ir` file format, and the
  packet-radio settings with their region check.
- Pimoroni's display driver 2.7.1: the pins the 13.3-inch panel uses, and so the nine it leaves
  free.
- Pi overlay and tool documentation: the infrared overlay, its default pin and the keymap format.
- Raspberry Pi's announcement that OS 6.2 ends passwordless sudo on new installs and leaves
  upgrades alone.

**Reported by a search summary; the page itself was not opened**

- The panel's rear connector and what it carries.
- The Flipper's 3V3 current limit and its dropout when the SD card mounts.
- Console auto-login on Pi OS Lite images made with Raspberry Pi Imager.
- Every price, the RTL-SDR V4 being discontinued, and the speaker's range.
- The Zero's firmware moving to maintenance, and all Flipper One details.
- European and US limits for the 433 MHz band.

**Still to prove on the bench**

- What drives the wall screen and whether it takes a Bluetooth keyboard.
- The ESP32-C3's serial pins, and whether the Flipper's 3V3 pin holds it up during Wi-Fi bursts.
- The infrared overlay on a Pi 5, and whether the rear connector carries power.
- The wire order of the Pi 5 debug cable.
- Whether any outdoor sensor is audible at the window.
- Every code sample in this file.

## Sources

- Flipper Zero firmware, tag 1.5.1: <https://github.com/flipperdevices/flipperzero-firmware>
  (`documentation/js/js_serial.md`, `documentation/file_formats/InfraredFileFormats.md`,
  `lib/subghz/devices/cc1101_configs.c`, `targets/f7/furi_hal/furi_hal_region.c`)
- Flipper HID controllers: <https://docs.flipper.net/zero/apps/controllers>
- Flipper GPIO and modules: <https://docs.flipper.net/zero/gpio-and-modules>
- Weather Station app source: <https://github.com/flipperdevices/flipperzero-good-faps/tree/dev/weather_station>
- ESP32 and CC1101 talking to the Flipper's packet radio: <https://github.com/xitiomet/flipperzero-chat-esp32>
- Pimoroni `inky` 2.7.1: <https://pypi.org/project/inky/2.7.1/>
- GPIO behind the Inky Impression, forum thread: <https://forums.pimoroni.com/t/using-pi-gpio-pins-while-plugged-into-inky-impression/28613>
- Raspberry Pi debug connector specification: <https://datasheets.raspberrypi.com/debug/debug-connector-specification.pdf>
- Raspberry Pi OS sudo change: <https://www.raspberrypi.com/news/a-security-update-for-raspberry-pi-os/>
- `rtl_433` manual: <https://manpages.ubuntu.com/manpages/noble/man1/rtl_433.1.html>
- RTL-SDR V4L notes: <https://www.rtl-sdr.com/v4l/>
- European short-range device limits, ERC Recommendation 70-03: <https://docdb.cept.org/download/4635>
- Future of Flipper Zero development: <https://blog.flipper.net/future-of-flipper-zero-development/>
- Flipper One campaign: <https://www.kickstarter.com/projects/flipper-devices/flipper-one>

# Hamnix handheld: parts survey (phase 1, 2026-11-29)

For [decisions/0010](../decisions/0010-hamnix-handheld.md). Research only: nothing is laid out, and David has
not chosen among the options. Feasibility (fan-out, programming, power, thickness) is in
[feasibility.md](feasibility.md); the recommended set as a list is
[`bom/handheld/handheld-bom-draft.csv`](../../bom/handheld/handheld-bom-draft.csv).

**How stock was read.** All figures were read on **2026-11-29**. JLCPCB/LCSC figures come from JLCPCB's parts
interface (the same one `bom/tools/make_bom.py` uses); the part page is `https://jlcpcb.com/partdetail/<code>`.
DigiKey figures come from `https://www.digikey.com/en/products/result?keywords=<part>`. Mouser pages timed out
and were not read. Prices are for quantity 1 in USD. "JLC" means JLCPCB can fit it from its own shelf;
"DigiKey" means JLCPCB has to order it in (its global-sourcing service) or it is fitted by hand.

**The rule** ([parts must be orderable](../decisions/0010-hamnix-handheld.md#rules-that-still-hold)): only parts
in production, orderable in ones with a listed price and visible stock. Parts that fail are named in one line
under each table as near-misses.

---

## 1. Brain: NXP i.MX RT1062

| Part | Grade | Package | Stock 2026-11-29 | Price | Note |
|---|---|---|---|---|---|
| **MIMXRT1062DVJ6B** | 600 MHz, consumer (Tj 0 to 95 °C), B silicon | 196 MAPBGA **12 x 12 mm, 0.8 mm pitch**, 1.52 mm max | **DigiKey 468**; JLC C3216699: 1 | $14.55 (DigiKey); $15.60 (JLC) | The Teensy 4.1's exact chip. The only package that fans out on 4 layers at JLCPCB's standard rules (feasibility 2a) |
| MIMXRT1061DVJ6B | same, without LCD controller, camera port and PXP | 12 x 12, 0.8 mm | DigiKey 57; JLC 0 | $13.61 | Works (the panel is SPI, so the LCD controller is not used), but loses the PXP blitter and the exact Teensy part. Not worth $0.94 |
| MIMXRT1062CVL5B | 528 MHz, industrial | 196 MAPBGA **10 x 10 mm, 0.65 mm pitch** | JLC C2990557: 1,269 | $10.67 | Plentiful at JLC, but 0.65 mm pitch needs via-in-pad: a 6-layer board in practice |
| MIMXRT1062DVL6B | 600 MHz, consumer | 10 x 10, 0.65 mm | JLC C2847497: 32; DigiKey (related item, $13.04) | $13.79 | Same pitch problem |
| MIMXRT1061DVL6B | 600 MHz, consumer | 10 x 10, 0.65 mm | JLC C2908815: 1,140 | $8.48 | Same pitch problem |

Near-misses: MIMXRT1064DVJ6B (4 MB flash inside, 12 x 12) DigiKey 0, JLC 0; MIMXRT1064DVL6B JLC 28 (0.65 mm).
The RT1060 family has **no leaded package**: the data sheet (IMXRT1060CEC rev 4, Table 1) lists only the two 196
MAPBGAs. LQFP exists only in the smaller RT1020/1024 (256 KB RAM; MIMXRT1021DAG5A JLC 0, MIMXRT1024DAG5A JLC 6).

**Recommendation: MIMXRT1062DVJ6B**, bought through DigiKey (468 in stock). JLCPCB has 1, so the order needs
JLCPCB's global sourcing or a consigned part.

## 2. PSRAM

The RT1062 maps two QSPI PSRAMs on FlexSPI2 (GPIO_EMC_22, 24-29), as the Teensy 4.1 does.

| Part | Size | Package, height | Stock | Price | Note |
|---|---|---|---|---|---|
| **APS6404L-3SQR-ZR** | 8 MB | USON-8 3 x 2 mm, about 0.55 mm (height not printed in the data sheet text; typical USON) | **JLC C3040877: 1,149** | $4.87 | 133 MHz wrapped burst at 3.0 V, 109 MHz at 3.3 V, 84 MHz linear burst across rows. Standby 140 µA max, 100 µA typ at 25 °C (data sheet rev 2.3, table 6) |
| APS6404L-3SQN-SN | 8 MB | SOP-8, 1.75 mm | JLC C3028887: 623 | $5.35 | The Teensy's own footprint; too tall for this board |
| IS66WVS8M8FBLL-104NLI | 8 MB | SOIC-8 | JLC C39372041: 3 | $11.37 | Too few |

Near-miss: **IS66WVS16M8FBLL-104NLI (16 MB, the ProtoSupplies part): JLC 0, not found at DigiKey**; Mouser not
readable. It fails the rule today.

**Recommendation: two APS6404L-3SQR-ZR = 16 MB.** 32 MB (as on David's ProtoSupplies board) needs the 16 MB ISSI
part, which has no stock.

## 3. NOR flash (code and file system)

| Part | Size | Package, height | Stock | Price |
|---|---|---|---|---|
| **W25Q128JVPIQ** | 16 MB, 3.3 V | WSON-8 5 x 6, 0.8 mm | **JLC C190862: 8,971** | $3.24 |
| GD25Q128EWIGR | 16 MB | WSON-8 5 x 6 | JLC C2982923: 1,741 | $3.32 |
| W25Q64JVXGIQ | 8 MB | XSON-8 4 x 4, thinner | JLC C2940195: 4,658 | $7.32 |

The NXP ROM reads its own configuration block (FCB) from the flash, so the quad-enable setting of "Q" parts is
handled there (PJRC's bootloader chip had trouble with "Q" parts; that does not apply to the ROM boot).
**Recommendation: W25Q128JVPIQ.**

## 4. Supplies

The RT1062 makes its own core voltage: an internal DC-DC (DCDC_IN 3.3 V, an external 4.7 µH inductor on
DCDC_LP, output sensed at DCDC_SENSE and fed back to VDD_SOC_IN). PJRC's Teensy 4.1 schematic shows exactly this
with a single 3.3 V regulator (TLV75733P) feeding everything. So the board needs **one 3.3 V rail** plus a tiny
always-on supply for the RTC domain.

| Job | Part | Package | Stock | Price | Why |
|---|---|---|---|---|---|
| 3.3 V from the cell (3.0-4.2 V) | **TPS63802DLAR** buck-boost, 2 A, 11 µA quiescent | VSON-10 2 x 3 | **JLC C2845237: 12,411** | $0.96 | Holds 3.3 V when the cell falls below 3.4 V, so the whole cell is used. Used in the hack pad design |
| its inductor | DFE201612E-R47M=P2, 0.47 µH | 2016, 1.2 mm | JLC C668312: 387 | $0.18 | TI's recommended value |
| RT1062 DC-DC inductor | DFE201612E-4R7M=P2, 4.7 µH, 1.2/1.8 A | 2016, 1.2 mm | JLC C3223763: 3,441 | $0.18 | Value as in the Teensy 4.1 and NXP's guide |
| Always-on 3.0 V for VDD_SNVS_IN (RTC, ON/OFF logic) | **TPS7A0230PDQNR**, 25 nA quiescent | X2SON 1 x 1 | JLC C2867950: 376 | $0.91 | Must be up before everything else (NXP HDG power-up rules) |
| alternative | TPS7A0230PDBVR | SOT-23-5 | JLC C3747031: 22,369 | $0.32 | Same part, taller package |
| Reset (holds POR_B low during power-up) | TPS3839G33DQNR | X2SON 1 x 1 | JLC C128421: 784 | $0.69 | NXP HDG: "POR_B should be held low during the entire power up sequence" |
| low-power alternative 3.3 V | TPS63900DSKR, 75 nA quiescent, 400 mA | WSON-10 | JLC C1518762: 12,695 | $1.00 | Too little current for Wi-Fi transmit peaks (ESP32-C6 up to 309 mA at 19 dBm) |
| buck only | TLV62569DBVR | SOT-23-5 | JLC C141836: 424,051 | $0.07 | Drops out below about 3.4 V cell; loses the bottom of the cell |

**Recommendation: TPS63802 for 3.3 V, enabled by the RT1062's PMIC_ON_REQ (as the Teensy enables its
regulator), and TPS7A0230 always on for the SNVS domain.** The DCDC_PSWITCH 1 ms delay is an RC network.

## 5. Crystals

| Job | Part | Package | Stock | Price |
|---|---|---|---|---|
| 24 MHz (required, fundamental; data sheet Table 11) | **NX3225GA-24MHZ-STD-CRG-2** (8 pF) | 3225 | JLC C156248: 5,376 | $0.39 |
| smaller | NX2016SA-24M-EXS00A-CS08891 (6 pF) | 2016 | JLC C6134314: 13,779 | $0.39 |
| 32.768 kHz (RTC; the internal 40 kHz oscillator costs about 25 µA more and is ±50 %) | **Q13FC13500002** (7 pF) | 3215 | JLC C48615: 49,151 | $0.20 |

## 6. USB-C socket

| Part | Mount | Height | Stock | Price |
|---|---|---|---|---|
| **HRO TYPE-C-31-M-14** | Mid-mount, sunk 1.1 mm into a board-edge cut-out | 2.86 mm overall, about 1.76 mm above the board (HRO drawing, 2017-12-26) | **JLC C223907: 2,103** | $0.37 |
| HRO TYPE-C-31-M-12 | Top mount | 3.2 mm class | JLC C165948: 386,956 | $0.19 |

With a 0.8 mm board the 1.1 mm sink makes the socket stand 0.3 mm proud of the other face. USB 2.0 only (the
RT1062 has high-speed USB; data and charging both). **Recommendation: TYPE-C-31-M-14.** USB ESD:
**USBLC6-2P6** (JLC C15999: 56,003, $0.28).

## 7. Charger with power path, and fuel gauge

| Job | Part | Package | Stock | Price | Note |
|---|---|---|---|---|---|
| **Charger** | **BQ24074RGTR**: 1.5 A linear, power path (the device runs from USB while the cell charges), input current limit, stand-alone (no I2C) | QFN-16 3 x 3 | **JLC C54313: 1,637** | $2.17 | Charge current set by a resistor: set ≤ 500 mA for the 1,200 mAh cell (its maximum is 0.5 C = 600 mA) |
| | BQ21080YBGR: 0.8 A, power path, I2C, ship mode | DSBGA-8 1.6 x 1.1 | JLC C6869615: 1,267 | $1.64 | Thinnest; 0.4 mm-pitch WCSP is harder to fit and inspect |
| | BQ25895RTWR: 5 A switching, I2C | QFN-24 4 x 4 | JLC C80200: 5,896 | $1.73 | Used in the hack pad; far more than this cell needs |
| | MCP73871T-2CCI/ML | QFN-20 4 x 4 | JLC C511310: 4,062 | $2.14 | Alternative stand-alone |
| **Fuel gauge** | **MAX17048G+T10** (ModelGauge, no sense resistor, I2C) | DFN-8 2 x 2 | **JLC C2682616: 9,597** | $1.95 | Carried over from the earlier designs |
| | BQ27441DRZR-G1B | SON-12 | JLC C473374: 797 | $2.83 | Needs a sense resistor; more accurate |

Near-misses: BQ25620RYKR JLC 113 (ok but marginal), MAX17260 JLC 25-86.

**Recommendation: BQ24074 + MAX17048.** USB-C needs only the two 5.1 kΩ CC pull-downs to be a 5 V sink.

## 8. Battery (under the panel)

The panel's outline sets the bay: the Hosyond-type panel is 55.5 x 84.96 mm (QD3525 spec), the Displaytech one
54.40 x 86.24 mm. A cell up to about 52 x 76 mm fits under it with room for the panel's cable to fold past.

| Part | L x W x T mm | Capacity | Stock | Price | Note |
|---|---|---|---|---|---|
| **Jauch LP305166JH+PCM+2 WIRES 70MM** | **66.0 x 51.5 x 3.3** | 1,200 mAh min, 1,220 typ (4.4 Wh) | **DigiKey 311** | $11.02 | Thinnest found. PCM (4.28 V / 3.00 V, 2-6 A trip), UN 38.3 yes, charge ≤ 0.5 C (600 mA), discharge ≤ 1 C. Bare wires (data sheet rev 2.1, 12/2024; DigiKey's link names a rev 1.1 "50 mm" variant: confirm lead length) |
| GlobTek BL1950P4071611S1PCPT | 76.5 x 61.5 x 4.5 | 1,950 mAh (7.2 Wh) | DigiKey 317 | $16.36 | 61.5 mm is wider than the panel: needs a body at least about 64 mm inside. Molex Micro-Latch plug (hack pad finding) |
| Adafruit 258 (PKCELL LP503562) | 62 x 34 x 5.0 | 1,200 mAh | DigiKey 2,933 (2026-11-27) | $9.95 | Thicker for the same energy |
| Jauch LP503562JU | 62 x 35 x 5.4 | 1,250 mAh | DigiKey 408 (2026-11-27) | $11.74 | Same |

Swelling: Li-polymer grows with cycling; the Jauch data sheet gives no after-cycling thickness, so the stack in
feasibility 2d allows **+0.3 mm** (an assumption, not a datasheet number). **Recommendation: Jauch LP305166JH
(3.3 mm)**; the GlobTek cell if David prefers 60 % more capacity for about 1.2 mm.

## 9. Keyboard switches and pitch

| Part | Size | Height | Force, travel, life | Stock | Price |
|---|---|---|---|---|---|
| **G-Switch GT-TC066A-H0035-L1** | 3.7 x 3.7 | **0.35 mm** | 160 gf, 0.15 ± 0.05 mm, 100,000 cycles (maker sheet) | **JLC C778137: 3,121** | $0.0675 |
| Panasonic EVP-BB2A9B000 | 2.6 x 1.6 | 0.53 mm | 1.6 N, 500,000 cycles | JLC C4365176: 278 | $0.46 |
| **Alps SKSWCFE010** | 3.0 x 2.0 | 0.6 mm | 2.45 N, 0.13 mm, 500,000 cycles | **JLC C255576: 9,024** | $0.16 |
| G-Switch GT-TC024B-H0060-L1 | 3.0 x 2.0 | 0.6 mm | 2.5 N, 100,000 cycles | JLC C778127: 9,789 | $0.07 |

The 0.35 mm G-Switch is the thinnest in stock; its life (100,000 presses) is a fifth of the Alps part's, and it is
a little-known maker. The Alps part has a footprint in `hardware/lib` already (`SW_Alps_SKSWCFE010_3x2mm`).
Proposal: **G-Switch 0.35 mm on the first board, Alps 0.6 mm as the fall-back** (the 0.25 mm difference is
small; choose after pressing both).

**Pitch.** The panel module is 54.4-55.5 mm wide, so the body is about 62-64 mm wide (BlackBerry Q10: 66.8 mm).
Ten columns over about 58 mm gives a **5.8 mm column pitch**; five rows at 5.2 mm give 50 keys in about
58 x 26 mm (number row, three letter rows, a bottom row with Ctrl, Fn, Sym, Shift, Space, the four arrows and
Enter). A 3.7 mm switch leaves 2.1 mm between switches; the 3 x 2 mm Alps leaves more. Scanned as a 5 x 10
matrix (15 GPIOs). Keys that are pressed together (Ctrl, Shift, Fn, Sym with letters) need a diode per key to
avoid ghosting: 1N4148W4 (BORN, DFN1006, JLC C42432416: 29,001, $0.015) or 1N4148WT (SOD-523, JLC C68948:
499,337). Layout is David's choice.

## 10. Wi-Fi and Bluetooth

| Part | What | Size | Stock | Price | Host link | Driver effort for a new OS |
|---|---|---|---|---|---|---|
| **ESP32-C6-MINI-1-N4** | Wi-Fi 6 2.4 GHz, Bluetooth LE 5, 802.15.4 | **13.2 x 16.6 x 2.4** (Espressif data sheet v1.5) | **JLC C5736265: 3,544** | $4.00 | SPI, SDIO or UART | **Low.** The C6 runs its own firmware and the TCP/IP stack. Choices: ESP-AT (Apache-2.0) over UART/SPI, where Hamnix sends text commands; ESP-Hosted-MCU (Espressif's host-MCU solution over SPI/SDIO, any MCU "with porting"); or our own C6 firmware that serves `/net` as 9P, which fits Hamnix Micro best. No binary blob in the Hamnix kernel |
| ESP32-C6-MINI-1-H4 | same, 105 °C | same | JLC C6553337: 1,047 | $4.45 | | |
| ESP32-C6-MINI-1U-H4 | U.FL antenna version | 13.2 x 12.5 x 2.4 | JLC C20627095: 3,099 | $4.13 | | |
| ESP32-C6FH4 (chip-down) | the bare chip | QFN-32 5 x 5 x 0.85 | JLC C6908287: 200 | $3.57 | | Same software; saves 1.5 mm but needs our own RF layout, crystal and antenna |
| ESP32-MINI-1-N4 | original ESP32: **Bluetooth Classic** + LE, Wi-Fi 4 | 19.0 x 13.2 | JLC C2980305: 3,031 | $4.01 | SPI/SDIO/UART | Needed only if Bluetooth audio headphones (A2DP) are wanted; the C6 has LE only |
| ESP32-C5-MINI-1-N4-V1.2 | dual-band (2.4 + 5 GHz) Wi-Fi 6 | 21.3 x 15.4 | JLC C54951860: 548 | $4.91 | | |
| Infineon CYW43439 (the Pico W radio) | Wi-Fi 4 + BT 5.2 | chip WLBGA 2.9 x 4.9 | JLC C5359496: **18** | $5.78 | SDIO/gSPI | **High.** The host runs the whole Wi-Fi driver: load a ~230 KB firmware blob, the WLAN control protocol, plus a TCP/IP stack and Bluetooth HCI on the RT1062. George Robotics' cyw43-driver is now MIT-licensed, which helps; it is still weeks of work |

Near-misses: Murata LBEE5KL1YN-814 (Type 1YN, CYW43439 module): DigiKey 6, JLC 0. Raspberry Pi RM2: not
found at DigiKey. CYW43439 bare chip: 18.

Current, from the ESP32-C6 data sheet v1.5 (Tables 6-5 to 6-8) and ESP-IDF's measured Wi-Fi power-save
figures (docs.espressif.com, "Low power mode in Wi-Fi scenarios", ESP32-C6, shielded box): transmit peak 309 mA
(BLE at 19 dBm); auto light-sleep while associated **0.92 mA at DTIM1, 0.37 mA at DTIM3, 0.17 mA at DTIM10**;
deep sleep 7 µA; off (CHIP_PU low) 1 µA.

**Recommendation: ESP32-C6-MINI-1-N4 as a network co-processor on LPSPI3 (4 lines + 4 control lines), off by
default.** Honest effort ranking for a from-scratch OS: ESP32 co-processor (days; driver is a framed SPI or
UART link) < CYW43439 (weeks; and no stock). Open for David: Bluetooth Classic audio or not (C6 vs ESP32).

## 11. 802.11ah (HaLow)

| Part | Chip | Size | Stock | Price | Host | Software |
|---|---|---|---|---|---|---|
| **Quectel FGH100MABMD** | Morse Micro MM6108 | 13.0 x 13.0 x 2.2 (Quectel) | **DigiKey 216** | $21.32 | SDIO or SPI | Morse Micro MM-IoT-SDK (github.com/MorseMicro/mm-iot-sdk): framework Apache-2.0; the driver core `morselib` is a **prebuilt library**, shipped for `arm-cortex-m7f` among others, under Morse Micro's own binary licence (`LicenseRef-MorseMicroBDL`), plus the chip firmware `mm6108.mbin`. Porting means writing its OS layer (threads, semaphores, timers) and SPI layer, and running lwIP on the RT1062 |
| Quectel FGH100MHAAMD | MM6108, 902-928 MHz | | DigiKey 0 (500 due 2027-03-29) | $16.34 | | |
| Quectel FGH200MAAMD | | | DigiKey 0 (2027-05-10) | $16.42 | | |
| Morse Micro MM8108-MF15457 | MM8108 | | DigiKey 0 | $25.74 | | |
| QSI WFAHLEXNI04 | MM6108 | | DigiKey 5, "ships in about 196 days" | $17.98 | | |
| Seeed Wio-WM6180 (109100041) | | | DigiKey 0 | $14.90 | | |

Only the FGH100MABMD passes the stock rule. DigiKey lists it as 850-950 MHz; which US channel plan and power its
firmware allows must be read from Quectel's documents before it is designed in. It also needs a 900 MHz antenna
(not selected; to be stock-checked with the module). Two cautions: the closed `morselib` would be linked into an
AGPL kernel (David, as copyright holder, can grant an exception, but the Morse licence text must be read first);
and 802.11ah access points are still uncommon. **Recommendation: leave HaLow off the first board** and reserve an
SPI chip-select and three GPIOs (IRQ, reset, wake) on the edge for a later daughter board.

## 12. Audio and microphone

The RT1062 has SAI (I2S) and **MQS**, a PWM audio output (MQS_LEFT/RIGHT on GPIO_EMC_14/EMC_13, GPIO_B0_01/B0_00
or GPIO_AD_B0_05/AD_B0_04; RM rev 3, IOMUX table). **It has no PDM microphone block** (the reference manual has
no PDM peripheral; PJRC's PDM input decodes PDM in software over SAI).

| Job | Part | Package, height | Stock | Price | Note |
|---|---|---|---|---|---|
| **Speaker amplifier** | **MAX98357AEWL+T**, I2S in, class D, 3.2 W | WLP-9 1.3 x 1.3, about 0.6 mm | **JLC C2682619: 8,899** | $0.60 | One part, no codec, shutdown pin |
| | MAX98357AETE+T | TQFN-16 3 x 3 | JLC C910544: 19,623 | $1.25 | Easier to fit |
| MQS route | NS4150B class-D amplifier fed from MQS through an RC filter | MSOP-8, 1.1 mm | JLC C189961: 133,949 | $0.15 | Saves $0.45 and the SAI; MQS is "medium quality" |
| **Microphone** | **TDK ICS-43434**, I2S digital | LGA 3.5 x 2.65 x 0.98 | **JLC C5656610: 9,708** | $4.26 | Shares SAI1's clocks with the amplifier (TX to amp, RX from mic): no software decimation |
| | TDK T3902 (MMICT390200012), PDM | LGA 3.5 x 2.65 x 0.98 | JLC C3171752: 5,298 | $1.56 | Cheaper; PDM decoded in software on SAI, as PJRC does |
| Headphone jack option: codec | Everest ES8316 (stereo headphone driver, mic input) | QFN-32 4 x 4 | JLC C365735: 4,296 | $0.92 | Only if a jack is wanted |
| | Everest ES8311 (mono codec) | QFN-20 3 x 3 | JLC C962342: 67,977 | $0.56 | Mono |
| Jack, 3-pole | XKB PJ-3528S, sunk in an edge notch | 4.1 mm body | JLC C2764617: 881 | $0.31 | The jack chosen for the hack pad |
| **Speaker** | **PUI AS01508AO-WP-R**, 8 Ω, 0.7 W | 15 x 11 x 3.2 | **DigiKey 63** | $4.19 | Sits beside the cell under the panel |

Near-misses: CUI CMS-15118D-SP (15 x 11 x 3.0) DigiKey 0 until 2027-01-25; NAU8315, WM8960, SGTL5000 (QFN-32)
JLC 0; TAS2505 JLC 5-18.

**Recommendation: MAX98357AEWL + ICS-43434 on SAI1, and the PUI speaker. No jack** on the first board (it adds
the codec and a 4.1 mm part at the edge); open for David.

## 13. microSD

| Part | Height | Stock | Price |
|---|---|---|---|
| **Molex 104031-0811** (push-pull, hinge-less) | **1.42 mm** | **JLC C585350: 41,077** | $0.68 |
| HRO TF-01A (push-push) | 1.85 mm | JLC C91145: 116,204 | $0.19 |

Near-miss: Molex 502774-0891 (1.8 mm) JLC 0. **Recommendation: Molex 104031-0811** (the hack pad's part), on
USDHC1 (GPIO_SD_B0_00-05), 4-bit.

## 14. ESD

USB: USBLC6-2P6 (above). Card and exposed lines: **TPD4E05U06DQAR** (4 lines, USON 1 x 2.5, JLC C138714:
20,484, $0.08). Single lines: **PESD5V0S1BL** (DFN1006, JLC C84374: 69,601, $0.03), as in `parts.py`.

## 15. Display and its connector

The development kit's panel (Hosyond, ST7796U + FT6336U) is the LCDwiki MSP3526 design: a bare **QD3525** glass
(55.5 x 84.96 x 2.5 mm, active 48.96 x 73.44, 48-pin cable, six white LEDs in parallel at 90 mA typ / 120 mA max,
3.2 V) with a 0.8 mm glass-film touch panel (FT6336U, 6-pin 0.5 mm cable). Specifications:
`lcdwiki.com/res/MSP3525_MSP3526/QD3525-Specifications-A.pdf` and `.../3.5inch_CTP_Module_FT6336U_Size.pdf`.
The QD3525's cable is made to be **soldered** to the module board (no connector), and **no seller listing the
bare QD3525 with price and stock was found** (searched 2026-11-29).

| Part | Driver, touch | Size, thickness | Cable | Backlight | Stock | Price |
|---|---|---|---|---|---|---|
| **Displaytech DT035CTFT-IPS-SHB-PTS** | ST7796UI (SPI or 16-bit RGB), capacitive touch (Sitronix ST1633i, I2C), 6H surface | 54.40 x 86.24 x **5.50** | one FPC, 40 positions listed (display, touch, LED) | 6 LEDs, 60 mA, 11.4-13.4 V (needs a boost driver); 850 cd/m² with touch | **DigiKey 141** | $52.71 |
| Displaytech DT035CTFT-IPS-SHB | same, no touch | 54.40 x 86.24 x **3.50** | same | same; 1,000 cd/m² | **DigiKey 179** | $33.73 |
| QD3525 + 0.8 mm CTP (the kit panel) | ST7796U + FT6336U | 55.5 x 84.96 x 2.5 + 0.8 = **3.3** | 48-pin, soldered | 6 x parallel, 90 mA at 3.2 V | not orderable bare | - |

Displaytech's specification (V1.1, 2025-07-11) gives the pin table but its outline drawing (cable pitch and
contact side) is not in the PDF; **the connector below is provisional until that drawing is read**. The touch
chip differs from the kit's FT6336U (a different, also simple, I2C driver).

| Job | Part | Height | Stock | Price |
|---|---|---|---|---|
| Panel cable, 40-pin 0.5 mm | **Hirose FH34SRJ-40S-0.5SH(50)** | 1.0 mm | JLC C506798: 15,705 | $0.38 |
| Touch cable, 6-pin 0.5 mm (for a kit-type panel) | Hirose FH34SRJ-6S-0.5SH(50) | 1.0 mm | JLC C224194: 69,180 | $0.09 |
| Backlight boost (Displaytech series LEDs) | **TPS61169DCKR** (footprint already in `hardware/lib`) | SC-70-5 | JLC C71045: 14,740 | $0.40 |

**Recommendation: Displaytech DT035CTFT-IPS-SHB-PTS** (orderable, same controller as the kit, touch included),
with an open choice for David: the non-touch DT035CTFT-IPS-SHB saves 2.0 mm and $19 but needs its own cover
window (feasibility 2d). The thinner kit-type glass becomes possible only if a bare-panel source with listed
stock turns up, or by reusing panels taken off Hosyond modules (soldered cable: hand work, not assembly).

## 16. Vibration motor (optional)

| Part | Size | Stock | Price |
|---|---|---|---|
| **LEADER LCM1027A2445F** (coin, 3 V, 80 mA) | 10 x 2.7 mm | JLC C2759984: 9,069 | $0.57 |
| LEADER LCM0820A2908F | 8 mm | JLC C2682302: 53 | $1.32 |

Driven by a small MOSFET (DMG1012T-7, JLC C20512: 17,482). It fits beside the cell under the panel. Optional.

## 17. Battery connection

The Jauch cell has bare wires. Either solder them to pads (thinnest) or crimp a JST SH plug onto them and fit
**JST SM02B-SRSS-TB(LF)(SN)** (right-angle, 2.9 mm, JLC C160402: 17,996, $0.12). Open for David.

---

## Things that failed the stock rule (one line each)

- IS66WVS16M8FBLL (16 MB PSRAM, ProtoSupplies' part): JLC 0, not at DigiKey.
- MIMXRT1064DVJ6B (RT1064 with internal flash, 0.8 mm): DigiKey 0, JLC 0.
- CYW43439: chip 18 at JLC; Murata Type 1YN module 6 at DigiKey; RM2 not found.
- HaLow modules other than FGH100MABMD: 0-5 in stock.
- QD3525 bare panel (the kit's glass): no listing with price and stock.
- PJRC bootloader chip (MKL02, $6.25 at pjrc.com): price listed, no stock figure shown; not needed (feasibility 2b).
- Thin speakers CMS-15118D-SP and the SP-1511 family: 0.

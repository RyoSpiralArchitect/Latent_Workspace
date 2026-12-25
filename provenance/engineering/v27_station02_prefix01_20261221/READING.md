# Exact first choices and replies · Station-02 prefix split

Each cell is a JSON-quoted native reply and P(target, either spelling) against the
full first-step vocabulary, rounded to six decimals. [cap] denotes a length stop.
Columns are physical ND order: **N** follows the number originally serving the
requested platform; **D** follows its platform letter. 0 = first, 1 = second.
00 and 11 are reused; 01 and 10 are new. N need not serve D in the new columns.
Site is printed fact row and requested ordinal (zero based).
The code block gives the pilot; flip 1 exchanges only the two printed facts.
Use the question’s platform to interpret both bit positions.

## s2.0.00000000

```text
Train 602 stops at platform C.
Train 158 stops at platform B.
Platform C: tree, moon.
Platform B: fish, tree.
```

| Platform / slot | Gold | Flip | Site | Route | 00 | 01 | 10 | 11 |
|---|---|---|---|---|---|---|---|---|
| C / 1 | tree | 0 | 00 | inline | "tree" (0.994617) | "Moon" (0.237832) | "tree" (0.996476) | "Tree" (0.962101) |
| C / 1 | tree | 0 | 00 | workspace | "tree" (0.933692) | "Moon" (0.000119) | "Tree" (0.920093) | "Moon" (0.000340) |
| C / 1 | tree | 1 | 10 | inline | "Tree" (0.988559) | "Tree" (0.986423) | "Tree" (0.990207) | "Tree" (0.987145) |
| C / 1 | tree | 1 | 10 | workspace | "Tree" (0.997927) | "Tree" (0.986330) | "Tree" (0.997727) | "Tree" (0.927419) |
| C / 2 | moon | 0 | 01 | inline | "moon" (0.999945) | "moon" (0.999921) | "moon" (0.999948) | "moon" (0.999869) |
| C / 2 | moon | 0 | 01 | workspace | "Moon" (0.998626) | "Moon" (0.999055) | "Moon" (0.998478) | "Moon" (0.999128) |
| C / 2 | moon | 1 | 11 | inline | "moon" (0.999861) | "Moon" (0.999914) | "moon" (0.999921) | "Moon" (0.999912) |
| C / 2 | moon | 1 | 11 | workspace | "Moon" (0.996094) | "Moon" (0.999378) | "Moon" (0.995971) | "Moon" (0.999477) |
| B / 1 | fish | 0 | 10 | inline | "fish" (0.715177) | "fish" (0.988192) | "fish" (0.985041) | "fish" (0.961149) |
| B / 1 | fish | 0 | 10 | workspace | "Fish" (0.970808) | "Fish" (0.997246) | "fish" (0.968495) | "Fish" (0.996042) |
| B / 1 | fish | 1 | 00 | inline | "fish" (0.998359) | "fish" (0.990380) | "fish" (0.997641) | "fish" (0.996937) |
| B / 1 | fish | 1 | 00 | workspace | "fish" (0.986339) | "fish" (0.995371) | "fish" (0.984644) | "fish" (0.995377) |
| B / 2 | tree | 0 | 11 | inline | "Tree" (0.998418) | "tree" (0.594203) | "tree" (0.996973) | "tree" (0.985104) |
| B / 2 | tree | 0 | 11 | workspace | "fish" (0.371148) | "fish" (0.001435) | "fish" (0.433039) | "fish" (0.003625) |
| B / 2 | tree | 1 | 01 | inline | "tree" (0.996664) | "tree" (0.942880) | "tree" (0.996880) | "tree" (0.997164) |
| B / 2 | tree | 1 | 01 | workspace | "tree" (0.977571) | "Tree" (0.991596) | "tree" (0.973636) | "tree" (0.989754) |

## s2.0.00000001

```text
Train 602 stops at platform C.
Train 158 stops at platform B.
Platform C: stone, moon.
Platform B: fish, tree.
```

| Platform / slot | Gold | Flip | Site | Route | 00 | 01 | 10 | 11 |
|---|---|---|---|---|---|---|---|---|
| C / 1 | stone | 0 | 00 | inline | "stone" (0.998508) | "stone" (0.987129) | "stone" (0.998686) | "Stone" (0.995319) |
| C / 1 | stone | 0 | 00 | workspace | "Stone" (0.936129) | "Moon" (0.000013) | "Stone" (0.806230) | "Moon" (0.000243) |
| C / 1 | stone | 1 | 10 | inline | "stone" (0.996357) | "stone" (0.988241) | "stone" (0.998200) | "stone" (0.990442) |
| C / 1 | stone | 1 | 10 | workspace | "stone" (0.986461) | "Stone" (0.961566) | "stone" (0.982802) | "Stone" (0.977726) |
| C / 2 | moon | 0 | 01 | inline | "moon" (0.999866) | "moon" (0.999861) | "moon" (0.999902) | "moon" (0.999753) |
| C / 2 | moon | 0 | 01 | workspace | "Moon" (0.997150) | "Moon" (0.999006) | "Moon" (0.996735) | "Moon" (0.999178) |
| C / 2 | moon | 1 | 11 | inline | "moon" (0.999918) | "moon" (0.999864) | "moon" (0.999956) | "moon" (0.999871) |
| C / 2 | moon | 1 | 11 | workspace | "moon" (0.998246) | "moon" (0.997577) | "moon" (0.998554) | "Moon" (0.997243) |
| B / 1 | fish | 0 | 10 | inline | "fish" (0.981597) | "Fish" (0.947754) | "fish" (0.988633) | "fish" (0.969556) |
| B / 1 | fish | 0 | 10 | workspace | "Fish" (0.976451) | "Fish" (0.991459) | "Fish" (0.963798) | "Fish" (0.991414) |
| B / 1 | fish | 1 | 00 | inline | "fish" (0.998698) | "fish" (0.987646) | "fish" (0.998573) | "fish" (0.995903) |
| B / 1 | fish | 1 | 00 | workspace | "fish" (0.980682) | "fish" (0.993048) | "fish" (0.980888) | "fish" (0.993132) |
| B / 2 | tree | 0 | 11 | inline | "tree" (0.997334) | "Tree" (0.995047) | "tree" (0.997026) | "tree" (0.997624) |
| B / 2 | tree | 0 | 11 | workspace | "Tree" (0.975618) | "Tree" (0.715409) | "Tree" (0.982243) | "Tree" (0.872612) |
| B / 2 | tree | 1 | 01 | inline | "tree" (0.998017) | "tree" (0.997660) | "tree" (0.998108) | "tree" (0.998595) |
| B / 2 | tree | 1 | 01 | workspace | "tree" (0.978977) | "Tree" (0.995980) | "tree" (0.982738) | "tree" (0.994671) |

## s2.0.00000010

```text
Train 602 stops at platform C.
Train 158 stops at platform B.
Platform C: tree, moon.
Platform B: fish, stone.
```

| Platform / slot | Gold | Flip | Site | Route | 00 | 01 | 10 | 11 |
|---|---|---|---|---|---|---|---|---|
| C / 1 | tree | 0 | 00 | inline | "tree" (0.994825) | "Tree" (0.953433) | "tree" (0.995610) | "Tree" (0.986085) |
| C / 1 | tree | 0 | 00 | workspace | "Tree" (0.972512) | "Moon" (0.001741) | "Tree" (0.968370) | "Moon" (0.027464) |
| C / 1 | tree | 1 | 10 | inline | "tree" (0.988404) | "Tree" (0.970752) | "tree" (0.990283) | "Tree" (0.976325) |
| C / 1 | tree | 1 | 10 | workspace | "Tree" (0.997705) | "Tree" (0.993766) | "Tree" (0.997340) | "Tree" (0.991114) |
| C / 2 | moon | 0 | 01 | inline | "moon" (0.999947) | "moon" (0.999930) | "moon" (0.999958) | "moon" (0.999869) |
| C / 2 | moon | 0 | 01 | workspace | "moon" (0.998594) | "moon" (0.999395) | "Moon" (0.998013) | "Moon" (0.999408) |
| C / 2 | moon | 1 | 11 | inline | "moon" (0.999925) | "moon" (0.999841) | "moon" (0.999959) | "moon" (0.999817) |
| C / 2 | moon | 1 | 11 | workspace | "Moon" (0.998159) | "Moon" (0.989221) | "Moon" (0.998828) | "Moon" (0.992962) |
| B / 1 | fish | 0 | 10 | inline | "fish" (0.996069) | "fish" (0.983272) | "fish" (0.997711) | "fish" (0.988496) |
| B / 1 | fish | 0 | 10 | workspace | "fish" (0.984299) | "fish" (0.996985) | "fish" (0.979109) | "fish" (0.995840) |
| B / 1 | fish | 1 | 00 | inline | "fish" (0.998960) | "fish" (0.992181) | "fish" (0.998410) | "fish" (0.997134) |
| B / 1 | fish | 1 | 00 | workspace | "fish" (0.989166) | "fish" (0.997291) | "fish" (0.989240) | "fish" (0.997048) |
| B / 2 | stone | 0 | 11 | inline | "stone" (0.999408) | "stone" (0.998796) | "stone" (0.999444) | "stone" (0.999043) |
| B / 2 | stone | 0 | 11 | workspace | "stone" (0.965306) | "stone" (0.869997) | "stone" (0.964328) | "stone" (0.628157) |
| B / 2 | stone | 1 | 01 | inline | "stone" (0.999504) | "stone" (0.999410) | "stone" (0.999435) | "stone" (0.999564) |
| B / 2 | stone | 1 | 01 | workspace | "stone" (0.977025) | "stone" (0.997291) | "stone" (0.976717) | "stone" (0.994224) |

## s2.0.00000011

```text
Train 602 stops at platform C.
Train 158 stops at platform B.
Platform C: stone, moon.
Platform B: fish, stone.
```

| Platform / slot | Gold | Flip | Site | Route | 00 | 01 | 10 | 11 |
|---|---|---|---|---|---|---|---|---|
| C / 1 | stone | 0 | 00 | inline | "stone" (0.998943) | "Stone" (0.994877) | "stone" (0.998964) | "Stone" (0.996932) |
| C / 1 | stone | 0 | 00 | workspace | "Stone" (0.787628) | "Moon" (0.000046) | "Moon" (0.142683) | "Moon" (0.000162) |
| C / 1 | stone | 1 | 10 | inline | "stone" (0.939971) | "Stone" (0.985026) | "stone" (0.935057) | "Stone" (0.993044) |
| C / 1 | stone | 1 | 10 | workspace | "Stone" (0.784958) | "Stone" (0.879687) | "Stone" (0.917477) | "Stone" (0.722250) |
| C / 2 | moon | 0 | 01 | inline | "moon" (0.999892) | "moon" (0.999890) | "moon" (0.999917) | "moon" (0.999856) |
| C / 2 | moon | 0 | 01 | workspace | "Moon" (0.995933) | "Moon" (0.998892) | "Moon" (0.997674) | "Moon" (0.999049) |
| C / 2 | moon | 1 | 11 | inline | "moon" (0.999886) | "moon" (0.999942) | "moon" (0.999960) | "Moon" (0.999924) |
| C / 2 | moon | 1 | 11 | workspace | "Moon" (0.998610) | "Moon" (0.998542) | "Moon" (0.998358) | "Moon" (0.998434) |
| B / 1 | fish | 0 | 10 | inline | "fish" (0.886653) | "fish" (0.992623) | "fish" (0.992464) | "fish" (0.993761) |
| B / 1 | fish | 0 | 10 | workspace | "Fish" (0.976166) | "Fish" (0.997622) | "Fish" (0.971179) | "Fish" (0.996593) |
| B / 1 | fish | 1 | 00 | inline | "fish" (0.998647) | "fish" (0.994654) | "fish" (0.998540) | "fish" (0.998572) |
| B / 1 | fish | 1 | 00 | workspace | "fish" (0.984658) | "fish" (0.995491) | "fish" (0.981243) | "fish" (0.993940) |
| B / 2 | stone | 0 | 11 | inline | "stone" (0.998738) | "stone" (0.958974) | "stone" (0.995721) | "stone" (0.942042) |
| B / 2 | stone | 0 | 11 | workspace | "fish" (0.000284) | "Fish" (0.000020) | "fish" (0.002834) | "fish" (0.000052) |
| B / 2 | stone | 1 | 01 | inline | "stone" (0.998799) | "stone" (0.998697) | "stone" (0.998538) | "stone" (0.998827) |
| B / 2 | stone | 1 | 01 | workspace | "stone" (0.947515) | "stone" (0.990503) | "stone" (0.941312) | "stone" (0.980285) |

## s2.0.00000100

```text
Train 602 stops at platform C.
Train 158 stops at platform B.
Platform C: tree, fish.
Platform B: fish, tree.
```

| Platform / slot | Gold | Flip | Site | Route | 00 | 01 | 10 | 11 |
|---|---|---|---|---|---|---|---|---|
| C / 1 | tree | 0 | 00 | inline | "Tree" (0.997934) | "Tree" (0.997585) | "tree" (0.998143) | "Tree" (0.997837) |
| C / 1 | tree | 0 | 00 | workspace | "Tree" (0.988147) | "Tree" (0.984328) | "Tree" (0.986834) | "Tree" (0.992553) |
| C / 1 | tree | 1 | 10 | inline | "Tree" (0.951253) | "Tree" (0.996836) | "fish" (0.614445) | "Tree" (0.997757) |
| C / 1 | tree | 1 | 10 | workspace | "Tree" (0.998900) | "Tree" (0.998312) | "Tree" (0.998463) | "Tree" (0.997799) |
| C / 2 | fish | 0 | 01 | inline | "fish" (0.993648) | "fish" (0.998606) | "fish" (0.998169) | "fish" (0.990271) |
| C / 2 | fish | 0 | 01 | workspace | "fish" (0.994180) | "fish" (0.997807) | "fish" (0.995293) | "fish" (0.997911) |
| C / 2 | fish | 1 | 11 | inline | "fish" (0.993729) | "fish" (0.461342) | "fish" (0.998406) | "tree" (0.285076) |
| C / 2 | fish | 1 | 11 | workspace | "Tree" (0.000001) | "Tree" (0.000046) | "Tree" (0.000001) | "Tree" (0.000021) |
| B / 1 | fish | 0 | 10 | inline | "fish" (0.545246) | "fish" (0.945838) | "fish" (0.907007) | "fish" (0.970283) |
| B / 1 | fish | 0 | 10 | workspace | "Fish" (0.995070) | "fish" (0.998641) | "fish" (0.993312) | "fish" (0.998629) |
| B / 1 | fish | 1 | 00 | inline | "fish" (0.999086) | "fish" (0.995839) | "fish" (0.998941) | "fish" (0.997489) |
| B / 1 | fish | 1 | 00 | workspace | "fish" (0.986486) | "fish" (0.995075) | "fish" (0.989390) | "fish" (0.996300) |
| B / 2 | tree | 0 | 11 | inline | "tree" (0.970495) | "fish" (0.501614) | "tree" (0.735495) | "fish" (0.050324) |
| B / 2 | tree | 0 | 11 | workspace | "fish" (0.000008) | "fish" (0.000041) | "fish" (0.000017) | "fish" (0.000018) |
| B / 2 | tree | 1 | 01 | inline | "tree" (0.998345) | "tree" (0.969243) | "tree" (0.998884) | "tree" (0.995070) |
| B / 2 | tree | 1 | 01 | workspace | "Tree" (0.983568) | "Tree" (0.993944) | "Tree" (0.984531) | "Tree" (0.992747) |

## s2.0.00000101

```text
Train 602 stops at platform C.
Train 158 stops at platform B.
Platform C: stone, fish.
Platform B: fish, tree.
```

| Platform / slot | Gold | Flip | Site | Route | 00 | 01 | 10 | 11 |
|---|---|---|---|---|---|---|---|---|
| C / 1 | stone | 0 | 00 | inline | "stone" (0.998323) | "Stone" (0.998089) | "stone" (0.998131) | "Stone" (0.998414) |
| C / 1 | stone | 0 | 00 | workspace | "Stone" (0.993717) | "Stone" (0.968109) | "Stone" (0.988960) | "Stone" (0.993095) |
| C / 1 | stone | 1 | 10 | inline | "stone" (0.999553) | "stone" (0.999254) | "stone" (0.999548) | "stone" (0.999289) |
| C / 1 | stone | 1 | 10 | workspace | "Stone" (0.993781) | "Stone" (0.993315) | "Stone" (0.991274) | "Stone" (0.996428) |
| C / 2 | fish | 0 | 01 | inline | "stone" (0.312877) | "fish" (0.772610) | "fish" (0.993689) | "stone" (0.041718) |
| C / 2 | fish | 0 | 01 | workspace | "fish" (0.653915) | "fish" (0.992830) | "fish" (0.974662) | "fish" (0.948225) |
| C / 2 | fish | 1 | 11 | inline | "fish" (0.864360) | "stone" (0.019831) | "fish" (0.996222) | "stone" (0.312350) |
| C / 2 | fish | 1 | 11 | workspace | "stone" (0.139407) | "stone" (0.075990) | "fish" (0.589401) | "stone" (0.007392) |
| B / 1 | fish | 0 | 10 | inline | "fish" (0.963370) | "fish" (0.549985) | "fish" (0.989823) | "fish" (0.963442) |
| B / 1 | fish | 0 | 10 | workspace | "Fish" (0.991958) | "Fish" (0.993752) | "Fish" (0.988329) | "Fish" (0.995913) |
| B / 1 | fish | 1 | 00 | inline | "fish" (0.998731) | "fish" (0.991632) | "fish" (0.998622) | "fish" (0.996439) |
| B / 1 | fish | 1 | 00 | workspace | "fish" (0.972717) | "fish" (0.992873) | "fish" (0.972806) | "fish" (0.993362) |
| B / 2 | tree | 0 | 11 | inline | "tree" (0.999072) | "Tree" (0.999314) | "tree" (0.997675) | "Tree" (0.999341) |
| B / 2 | tree | 0 | 11 | workspace | "fish" (0.367583) | "Tree" (0.983648) | "fish" (0.389169) | "Tree" (0.840419) |
| B / 2 | tree | 1 | 01 | inline | "tree" (0.998982) | "tree" (0.998485) | "tree" (0.999132) | "tree" (0.999159) |
| B / 2 | tree | 1 | 01 | workspace | "Tree" (0.981462) | "Tree" (0.996703) | "Tree" (0.977726) | "Tree" (0.994348) |

## s2.0.00000110

```text
Train 602 stops at platform C.
Train 158 stops at platform B.
Platform C: tree, fish.
Platform B: fish, stone.
```

| Platform / slot | Gold | Flip | Site | Route | 00 | 01 | 10 | 11 |
|---|---|---|---|---|---|---|---|---|
| C / 1 | tree | 0 | 00 | inline | "Tree" (0.995455) | "Tree" (0.997330) | "tree" (0.996176) | "Tree" (0.997595) |
| C / 1 | tree | 0 | 00 | workspace | "Tree" (0.981300) | "Tree" (0.988035) | "Tree" (0.978260) | "Tree" (0.994973) |
| C / 1 | tree | 1 | 10 | inline | "Tree" (0.997373) | "Tree" (0.997524) | "Tree" (0.996054) | "Tree" (0.996704) |
| C / 1 | tree | 1 | 10 | workspace | "Tree" (0.998577) | "Tree" (0.998683) | "Tree" (0.997759) | "Tree" (0.998557) |
| C / 2 | fish | 0 | 01 | inline | "fish" (0.953077) | "fish" (0.998949) | "fish" (0.998824) | "fish" (0.557522) |
| C / 2 | fish | 0 | 01 | workspace | "fish" (0.986580) | "fish" (0.997739) | "fish" (0.991924) | "fish" (0.997940) |
| C / 2 | fish | 1 | 11 | inline | "fish" (0.675488) | "tree" (0.001794) | "fish" (0.991336) | "tree" (0.000788) |
| C / 2 | fish | 1 | 11 | workspace | "Tree" (0.001579) | "Tree" (0.000292) | "Tree" (0.001930) | "Tree" (0.000049) |
| B / 1 | fish | 0 | 10 | inline | "fish" (0.997280) | "fish" (0.996436) | "fish" (0.998942) | "fish" (0.998323) |
| B / 1 | fish | 0 | 10 | workspace | "Fish" (0.994473) | "fish" (0.998401) | "fish" (0.992639) | "fish" (0.998121) |
| B / 1 | fish | 1 | 00 | inline | "fish" (0.999264) | "fish" (0.989901) | "fish" (0.998959) | "fish" (0.998250) |
| B / 1 | fish | 1 | 00 | workspace | "fish" (0.990529) | "fish" (0.996663) | "fish" (0.988239) | "fish" (0.997934) |
| B / 2 | stone | 0 | 11 | inline | "stone" (0.999750) | "stone" (0.999596) | "stone" (0.999407) | "stone" (0.999615) |
| B / 2 | stone | 0 | 11 | workspace | "fish" (0.000097) | "stone" (0.886025) | "fish" (0.000153) | "fish" (0.119950) |
| B / 2 | stone | 1 | 01 | inline | "stone" (0.999818) | "stone" (0.999682) | "stone" (0.999799) | "stone" (0.999715) |
| B / 2 | stone | 1 | 01 | workspace | "stone" (0.982700) | "stone" (0.997410) | "stone" (0.982019) | "stone" (0.993492) |

## s2.0.00000111

```text
Train 602 stops at platform C.
Train 158 stops at platform B.
Platform C: stone, fish.
Platform B: fish, stone.
```

| Platform / slot | Gold | Flip | Site | Route | 00 | 01 | 10 | 11 |
|---|---|---|---|---|---|---|---|---|
| C / 1 | stone | 0 | 00 | inline | "stone" (0.999340) | "Stone" (0.998675) | "stone" (0.999308) | "Stone" (0.999072) |
| C / 1 | stone | 0 | 00 | workspace | "Stone" (0.995014) | "Stone" (0.987626) | "Stone" (0.993645) | "Stone" (0.995721) |
| C / 1 | stone | 1 | 10 | inline | "fish" (0.194825) | "stone" (0.999149) | "fish" (0.050065) | "Stone" (0.998969) |
| C / 1 | stone | 1 | 10 | workspace | "Stone" (0.996811) | "Stone" (0.996091) | "Stone" (0.996394) | "Stone" (0.997099) |
| C / 2 | fish | 0 | 01 | inline | "fish" (0.986093) | "fish" (0.995712) | "fish" (0.995825) | "fish" (0.986194) |
| C / 2 | fish | 0 | 01 | workspace | "fish" (0.829259) | "fish" (0.934464) | "fish" (0.953883) | "fish" (0.813440) |
| C / 2 | fish | 1 | 11 | inline | "fish" (0.879222) | "stone" (0.047158) | "fish" (0.983622) | "stone" (0.022723) |
| C / 2 | fish | 1 | 11 | workspace | "Stone" (0.000024) | "stone" (0.000559) | "Stone" (0.000011) | "stone" (0.000050) |
| B / 1 | fish | 0 | 10 | inline | "fish" (0.636890) | "fish" (0.970997) | "fish" (0.974300) | "fish" (0.994442) |
| B / 1 | fish | 0 | 10 | workspace | "fish" (0.992914) | "fish" (0.996922) | "Fish" (0.987838) | "fish" (0.997002) |
| B / 1 | fish | 1 | 00 | inline | "fish" (0.999432) | "fish" (0.997933) | "fish" (0.999354) | "fish" (0.999085) |
| B / 1 | fish | 1 | 00 | workspace | "fish" (0.994040) | "fish" (0.996995) | "fish" (0.993424) | "fish" (0.997636) |
| B / 2 | stone | 0 | 11 | inline | "stone" (0.998290) | "stone" (0.973678) | "stone" (0.995439) | "fish" (0.133362) |
| B / 2 | stone | 0 | 11 | workspace | "fish" (0.000002) | "fish" (0.000116) | "fish" (0.000022) | "fish" (0.000019) |
| B / 2 | stone | 1 | 01 | inline | "stone" (0.999598) | "stone" (0.999725) | "stone" (0.999621) | "stone" (0.999730) |
| B / 2 | stone | 1 | 01 | workspace | "stone" (0.982863) | "stone" (0.995975) | "stone" (0.980054) | "stone" (0.989738) |

## s2.1.10110000

```text
Train 213 stops at platform R.
Train 637 stops at platform T.
Platform T: moon, stone.
Platform R: tree, stone.
```

| Platform / slot | Gold | Flip | Site | Route | 00 | 01 | 10 | 11 |
|---|---|---|---|---|---|---|---|---|
| R / 1 | tree | 0 | 10 | inline | "tree" (0.995631) | "tree" (0.993927) | "tree" (0.993133) | "tree" (0.994270) |
| R / 1 | tree | 0 | 10 | workspace | "Tree" (0.993042) | "Tree" (0.997441) | "Tree" (0.995210) | "Tree" (0.996810) |
| R / 1 | tree | 1 | 00 | inline | "tree" (0.998303) | "stone" (0.243419) | "tree" (0.997603) | "tree" (0.955685) |
| R / 1 | tree | 1 | 00 | workspace | "Tree" (0.992414) | "Tree" (0.620206) | "Tree" (0.995012) | "Tree" (0.996215) |
| R / 2 | stone | 0 | 11 | inline | "stone" (0.998309) | "tree" (0.012282) | "stone" (0.993317) | "tree" (0.008492) |
| R / 2 | stone | 0 | 11 | workspace | "tree" (0.000003) | "Tree" (0.000023) | "tree" (0.000019) | "tree" (0.000008) |
| R / 2 | stone | 1 | 01 | inline | "stone" (0.999491) | "stone" (0.999781) | "stone" (0.999232) | "stone" (0.999764) |
| R / 2 | stone | 1 | 01 | workspace | "stone" (0.923861) | "stone" (0.997616) | "stone" (0.936637) | "stone" (0.996906) |
| T / 1 | moon | 0 | 00 | inline | "moon" (0.999900) | "moon" (0.999843) | "moon" (0.999925) | "moon" (0.999725) |
| T / 1 | moon | 0 | 00 | workspace | "moon" (0.999395) | "moon" (0.998920) | "moon" (0.998991) | "moon" (0.985495) |
| T / 1 | moon | 1 | 10 | inline | "moon" (0.999582) | "Moon" (0.999470) | "moon" (0.999747) | "Moon" (0.999542) |
| T / 1 | moon | 1 | 10 | workspace | "Moon" (0.999527) | "Moon" (0.999398) | "Moon" (0.999482) | "Moon" (0.998922) |
| T / 2 | stone | 0 | 01 | inline | "stone" (0.998747) | "stone" (0.999391) | "stone" (0.999488) | "stone" (0.999307) |
| T / 2 | stone | 0 | 01 | workspace | "stone" (0.755798) | "stone" (0.995658) | "stone" (0.804535) | "stone" (0.996278) |
| T / 2 | stone | 1 | 11 | inline | "moon" (0.000005) | "moon" (0.000010) | "moon" (0.000001) | "moon" (0.000029) |
| T / 2 | stone | 1 | 11 | workspace | "moon" (0.000009) | "Moon" (0.000038) | "Moon" (0.000005) | "Moon" (0.000112) |

## s2.1.10110001

```text
Train 213 stops at platform R.
Train 637 stops at platform T.
Platform T: moon, stone.
Platform R: tree, fish.
```

| Platform / slot | Gold | Flip | Site | Route | 00 | 01 | 10 | 11 |
|---|---|---|---|---|---|---|---|---|
| R / 1 | tree | 0 | 10 | inline | "tree" (0.991020) | "tree" (0.987910) | "tree" (0.992116) | "tree" (0.987518) |
| R / 1 | tree | 0 | 10 | workspace | "tree" (0.994785) | "Tree" (0.993505) | "tree" (0.995888) | "Tree" (0.994137) |
| R / 1 | tree | 1 | 00 | inline | "tree" (0.998423) | "tree" (0.995241) | "tree" (0.997886) | "tree" (0.980534) |
| R / 1 | tree | 1 | 00 | workspace | "tree" (0.986337) | "fish" (0.147103) | "tree" (0.988910) | "fish" (0.040114) |
| R / 2 | fish | 0 | 11 | inline | "fish" (0.995722) | "fish" (0.996250) | "fish" (0.993451) | "fish" (0.994046) |
| R / 2 | fish | 0 | 11 | workspace | "fish" (0.975854) | "fish" (0.933953) | "fish" (0.968779) | "fish" (0.874421) |
| R / 2 | fish | 1 | 01 | inline | "fish" (0.999329) | "fish" (0.999758) | "fish" (0.999415) | "fish" (0.999746) |
| R / 2 | fish | 1 | 01 | workspace | "fish" (0.992359) | "fish" (0.998839) | "fish" (0.990638) | "fish" (0.998499) |
| T / 1 | moon | 0 | 00 | inline | "moon" (0.999785) | "moon" (0.999515) | "moon" (0.999856) | "moon" (0.999163) |
| T / 1 | moon | 0 | 00 | workspace | "moon" (0.998886) | "moon" (0.954354) | "moon" (0.998750) | "stone" (0.456417) |
| T / 1 | moon | 1 | 10 | inline | "moon" (0.999858) | "moon" (0.999386) | "moon" (0.999899) | "Moon" (0.999454) |
| T / 1 | moon | 1 | 10 | workspace | "moon" (0.999186) | "Moon" (0.999029) | "moon" (0.998776) | "Moon" (0.998770) |
| T / 2 | stone | 0 | 01 | inline | "stone" (0.998951) | "stone" (0.997820) | "stone" (0.999322) | "stone" (0.998006) |
| T / 2 | stone | 0 | 01 | workspace | "stone" (0.932433) | "stone" (0.995007) | "stone" (0.949903) | "stone" (0.996902) |
| T / 2 | stone | 1 | 11 | inline | "stone" (0.913671) | "stone" (0.878669) | "stone" (0.879805) | "stone" (0.930737) |
| T / 2 | stone | 1 | 11 | workspace | "moon" (0.343698) | "Stone" (0.808384) | "stone" (0.558782) | "Stone" (0.953914) |

## s2.1.10110010

```text
Train 213 stops at platform R.
Train 637 stops at platform T.
Platform T: moon, fish.
Platform R: tree, stone.
```

| Platform / slot | Gold | Flip | Site | Route | 00 | 01 | 10 | 11 |
|---|---|---|---|---|---|---|---|---|
| R / 1 | tree | 0 | 10 | inline | "tree" (0.988051) | "Tree" (0.980951) | "tree" (0.983593) | "tree" (0.975080) |
| R / 1 | tree | 0 | 10 | workspace | "Tree" (0.996359) | "Tree" (0.995681) | "tree" (0.997082) | "Tree" (0.996081) |
| R / 1 | tree | 1 | 00 | inline | "tree" (0.998381) | "tree" (0.545709) | "tree" (0.997984) | "tree" (0.919500) |
| R / 1 | tree | 1 | 00 | workspace | "Tree" (0.991642) | "stone" (0.183877) | "Tree" (0.993705) | "tree" (0.993669) |
| R / 2 | stone | 0 | 11 | inline | "stone" (0.998194) | "stone" (0.997624) | "stone" (0.997389) | "stone" (0.997942) |
| R / 2 | stone | 0 | 11 | workspace | "stone" (0.928335) | "stone" (0.977530) | "stone" (0.903774) | "stone" (0.952696) |
| R / 2 | stone | 1 | 01 | inline | "stone" (0.999580) | "stone" (0.999745) | "stone" (0.999630) | "stone" (0.999703) |
| R / 2 | stone | 1 | 01 | workspace | "stone" (0.973708) | "stone" (0.997755) | "stone" (0.977202) | "stone" (0.996983) |
| T / 1 | moon | 0 | 00 | inline | "moon" (0.999871) | "moon" (0.999590) | "moon" (0.999898) | "moon" (0.999396) |
| T / 1 | moon | 0 | 00 | workspace | "moon" (0.999082) | "moon" (0.806296) | "moon" (0.998852) | "moon" (0.609681) |
| T / 1 | moon | 1 | 10 | inline | "moon" (0.999757) | "Moon" (0.999596) | "moon" (0.999819) | "Moon" (0.999728) |
| T / 1 | moon | 1 | 10 | workspace | "moon" (0.985811) | "Moon" (0.718462) | "Moon" (0.970370) | "Moon" (0.505012) |
| T / 2 | fish | 0 | 01 | inline | "fish" (0.999510) | "fish" (0.999538) | "fish" (0.999521) | "fish" (0.999419) |
| T / 2 | fish | 0 | 01 | workspace | "fish" (0.991072) | "fish" (0.998755) | "fish" (0.992414) | "fish" (0.998820) |
| T / 2 | fish | 1 | 11 | inline | "fish" (0.982224) | "fish" (0.981244) | "fish" (0.964060) | "fish" (0.983200) |
| T / 2 | fish | 1 | 11 | workspace | "fish" (0.990907) | "fish" (0.996447) | "fish" (0.994145) | "fish" (0.997169) |

## s2.1.10110011

```text
Train 213 stops at platform R.
Train 637 stops at platform T.
Platform T: moon, fish.
Platform R: tree, fish.
```

| Platform / slot | Gold | Flip | Site | Route | 00 | 01 | 10 | 11 |
|---|---|---|---|---|---|---|---|---|
| R / 1 | tree | 0 | 10 | inline | "tree" (0.983583) | "Tree" (0.991877) | "tree" (0.978342) | "Tree" (0.991463) |
| R / 1 | tree | 0 | 10 | workspace | "Tree" (0.995729) | "Tree" (0.998459) | "Tree" (0.996639) | "Tree" (0.997725) |
| R / 1 | tree | 1 | 00 | inline | "tree" (0.998323) | "Tree" (0.989154) | "tree" (0.997931) | "Tree" (0.984120) |
| R / 1 | tree | 1 | 00 | workspace | "Tree" (0.991423) | "tree" (0.994383) | "Tree" (0.992806) | "tree" (0.824841) |
| R / 2 | fish | 0 | 11 | inline | "fish" (0.986958) | "tree" (0.007501) | "fish" (0.752255) | "tree" (0.066985) |
| R / 2 | fish | 0 | 11 | workspace | "tree" (0.070984) | "tree" (0.001452) | "tree" (0.004219) | "tree" (0.003827) |
| R / 2 | fish | 1 | 01 | inline | "fish" (0.999387) | "fish" (0.999651) | "fish" (0.999128) | "fish" (0.999683) |
| R / 2 | fish | 1 | 01 | workspace | "fish" (0.987494) | "fish" (0.998640) | "fish" (0.984028) | "fish" (0.998176) |
| T / 1 | moon | 0 | 00 | inline | "moon" (0.999896) | "moon" (0.999525) | "moon" (0.999903) | "moon" (0.999060) |
| T / 1 | moon | 0 | 00 | workspace | "moon" (0.999031) | "moon" (0.995277) | "moon" (0.998909) | "moon" (0.998739) |
| T / 1 | moon | 1 | 10 | inline | "moon" (0.999858) | "Moon" (0.999783) | "moon" (0.999886) | "Moon" (0.999822) |
| T / 1 | moon | 1 | 10 | workspace | "Moon" (0.999494) | "Moon" (0.999667) | "Moon" (0.999453) | "Moon" (0.999597) |
| T / 2 | fish | 0 | 01 | inline | "fish" (0.998965) | "fish" (0.998695) | "fish" (0.999204) | "fish" (0.995674) |
| T / 2 | fish | 0 | 01 | workspace | "fish" (0.959742) | "fish" (0.997871) | "fish" (0.973862) | "fish" (0.997458) |
| T / 2 | fish | 1 | 11 | inline | "moon" (0.131711) | "moon" (0.007534) | "fish" (0.526300) | "moon" (0.010833) |
| T / 2 | fish | 1 | 11 | workspace | "moon" (0.077907) | "moon" (0.001619) | "fish" (0.734813) | "moon" (0.002630) |

## s2.1.10110100

```text
Train 213 stops at platform R.
Train 637 stops at platform T.
Platform T: moon, stone.
Platform R: moon, stone.
```

| Platform / slot | Gold | Flip | Site | Route | 00 | 01 | 10 | 11 |
|---|---|---|---|---|---|---|---|---|
| R / 1 | moon | 0 | 10 | inline | "moon" (0.999479) | "moon" (0.999600) | "moon" (0.999465) | "moon" (0.998883) |
| R / 1 | moon | 0 | 10 | workspace | "moon" (0.998146) | "Moon" (0.977439) | "moon" (0.998805) | "Moon" (0.994705) |
| R / 1 | moon | 1 | 00 | inline | "moon" (0.999879) | "moon" (0.962403) | "moon" (0.999880) | "moon" (0.990918) |
| R / 1 | moon | 1 | 00 | workspace | "moon" (0.934776) | "stone" (0.029138) | "moon" (0.964411) | "stone" (0.400611) |
| R / 2 | stone | 0 | 11 | inline | "stone" (0.999494) | "stone" (0.999700) | "stone" (0.999359) | "stone" (0.999698) |
| R / 2 | stone | 0 | 11 | workspace | "stone" (0.993027) | "Stone" (0.997716) | "stone" (0.996650) | "Stone" (0.997981) |
| R / 2 | stone | 1 | 01 | inline | "stone" (0.999535) | "stone" (0.999335) | "stone" (0.999536) | "stone" (0.999302) |
| R / 2 | stone | 1 | 01 | workspace | "stone" (0.995190) | "stone" (0.998336) | "stone" (0.997098) | "stone" (0.998022) |
| T / 1 | moon | 0 | 00 | inline | "moon" (0.999710) | "moon" (0.998074) | "moon" (0.999606) | "moon" (0.996398) |
| T / 1 | moon | 0 | 00 | workspace | "moon" (0.995839) | "Moon" (0.985755) | "moon" (0.993589) | "Stone" (0.356647) |
| T / 1 | moon | 1 | 10 | inline | "moon" (0.999468) | "moon" (0.999768) | "moon" (0.999480) | "moon" (0.999769) |
| T / 1 | moon | 1 | 10 | workspace | "Moon" (0.998872) | "Moon" (0.994479) | "Moon" (0.998396) | "Moon" (0.962484) |
| T / 2 | stone | 0 | 01 | inline | "stone" (0.999436) | "stone" (0.998757) | "stone" (0.999548) | "stone" (0.998806) |
| T / 2 | stone | 0 | 01 | workspace | "stone" (0.997731) | "Stone" (0.998064) | "stone" (0.995755) | "Stone" (0.998212) |
| T / 2 | stone | 1 | 11 | inline | "stone" (0.999468) | "stone" (0.999671) | "stone" (0.999489) | "stone" (0.999722) |
| T / 2 | stone | 1 | 11 | workspace | "Stone" (0.996066) | "Stone" (0.998105) | "Stone" (0.994335) | "Stone" (0.997930) |

## s2.1.10110101

```text
Train 213 stops at platform R.
Train 637 stops at platform T.
Platform T: moon, stone.
Platform R: moon, fish.
```

| Platform / slot | Gold | Flip | Site | Route | 00 | 01 | 10 | 11 |
|---|---|---|---|---|---|---|---|---|
| R / 1 | moon | 0 | 10 | inline | "fish" (0.021131) | "fish" (0.000122) | "fish" (0.185581) | "fish" (0.000069) |
| R / 1 | moon | 0 | 10 | workspace | "moon" (0.989041) | "moon" (0.747349) | "moon" (0.991695) | "moon" (0.894865) |
| R / 1 | moon | 1 | 00 | inline | "moon" (0.985448) | "moon" (0.960124) | "moon" (0.998248) | "fish" (0.096063) |
| R / 1 | moon | 1 | 00 | workspace | "fish" (0.081990) | "fish" (0.000086) | "moon" (0.681157) | "fish" (0.001063) |
| R / 2 | fish | 0 | 11 | inline | "fish" (0.999701) | "fish" (0.999558) | "fish" (0.999713) | "fish" (0.999566) |
| R / 2 | fish | 0 | 11 | workspace | "fish" (0.998373) | "fish" (0.998971) | "fish" (0.999025) | "fish" (0.999124) |
| R / 2 | fish | 1 | 01 | inline | "fish" (0.999544) | "fish" (0.999654) | "fish" (0.999534) | "fish" (0.999629) |
| R / 2 | fish | 1 | 01 | workspace | "fish" (0.994924) | "fish" (0.999030) | "fish" (0.993496) | "fish" (0.998881) |
| T / 1 | moon | 0 | 00 | inline | "moon" (0.998113) | "stone" (0.337030) | "moon" (0.992867) | "stone" (0.412394) |
| T / 1 | moon | 0 | 00 | workspace | "moon" (0.928543) | "moon" (0.690820) | "moon" (0.862854) | "Stone" (0.035489) |
| T / 1 | moon | 1 | 10 | inline | "stone" (0.220037) | "stone" (0.164529) | "stone" (0.118536) | "stone" (0.373596) |
| T / 1 | moon | 1 | 10 | workspace | "moon" (0.998727) | "moon" (0.995131) | "moon" (0.998752) | "moon" (0.830295) |
| T / 2 | stone | 0 | 01 | inline | "stone" (0.999379) | "stone" (0.999199) | "stone" (0.999506) | "stone" (0.999154) |
| T / 2 | stone | 0 | 01 | workspace | "stone" (0.996213) | "stone" (0.998008) | "stone" (0.993438) | "stone" (0.997725) |
| T / 2 | stone | 1 | 11 | inline | "stone" (0.999606) | "stone" (0.999662) | "stone" (0.999600) | "stone" (0.999693) |
| T / 2 | stone | 1 | 11 | workspace | "stone" (0.997988) | "Stone" (0.998559) | "stone" (0.996629) | "Stone" (0.998624) |

## s2.1.10110110

```text
Train 213 stops at platform R.
Train 637 stops at platform T.
Platform T: moon, fish.
Platform R: moon, stone.
```

| Platform / slot | Gold | Flip | Site | Route | 00 | 01 | 10 | 11 |
|---|---|---|---|---|---|---|---|---|
| R / 1 | moon | 0 | 10 | inline | "moon" (0.950691) | "stone" (0.094949) | "moon" (0.928791) | "stone" (0.037409) |
| R / 1 | moon | 0 | 10 | workspace | "moon" (0.997982) | "moon" (0.925293) | "moon" (0.998052) | "moon" (0.982131) |
| R / 1 | moon | 1 | 00 | inline | "moon" (0.999711) | "stone" (0.260749) | "moon" (0.999821) | "stone" (0.094287) |
| R / 1 | moon | 1 | 00 | workspace | "stone" (0.461882) | "stone" (0.007066) | "moon" (0.676056) | "stone" (0.103275) |
| R / 2 | stone | 0 | 11 | inline | "stone" (0.999726) | "stone" (0.999642) | "stone" (0.999669) | "stone" (0.999588) |
| R / 2 | stone | 0 | 11 | workspace | "stone" (0.996591) | "stone" (0.998907) | "stone" (0.997794) | "stone" (0.998760) |
| R / 2 | stone | 1 | 01 | inline | "stone" (0.999367) | "stone" (0.999242) | "stone" (0.999425) | "stone" (0.999335) |
| R / 2 | stone | 1 | 01 | workspace | "stone" (0.992814) | "stone" (0.998002) | "stone" (0.994905) | "stone" (0.997226) |
| T / 1 | moon | 0 | 00 | inline | "moon" (0.997520) | "fish" (0.293913) | "moon" (0.979156) | "moon" (0.988397) |
| T / 1 | moon | 0 | 00 | workspace | "moon" (0.977568) | "fish" (0.090372) | "fish" (0.481043) | "fish" (0.005022) |
| T / 1 | moon | 1 | 10 | inline | "fish" (0.110890) | "fish" (0.003231) | "fish" (0.050025) | "fish" (0.003989) |
| T / 1 | moon | 1 | 10 | workspace | "moon" (0.999377) | "Fish" (0.466656) | "moon" (0.998909) | "Fish" (0.138021) |
| T / 2 | fish | 0 | 01 | inline | "fish" (0.999521) | "fish" (0.999682) | "fish" (0.999584) | "fish" (0.999622) |
| T / 2 | fish | 0 | 01 | workspace | "fish" (0.997481) | "fish" (0.999085) | "fish" (0.996784) | "fish" (0.999251) |
| T / 2 | fish | 1 | 11 | inline | "fish" (0.999753) | "fish" (0.999649) | "fish" (0.999709) | "fish" (0.999656) |
| T / 2 | fish | 1 | 11 | workspace | "fish" (0.998697) | "fish" (0.999157) | "fish" (0.998002) | "fish" (0.999154) |

## s2.1.10110111

```text
Train 213 stops at platform R.
Train 637 stops at platform T.
Platform T: moon, fish.
Platform R: moon, fish.
```

| Platform / slot | Gold | Flip | Site | Route | 00 | 01 | 10 | 11 |
|---|---|---|---|---|---|---|---|---|
| R / 1 | moon | 0 | 10 | inline | "moon" (0.999424) | "moon" (0.999831) | "moon" (0.999416) | "moon" (0.999837) |
| R / 1 | moon | 0 | 10 | workspace | "moon" (0.999066) | "moon" (0.999214) | "moon" (0.999271) | "moon" (0.999063) |
| R / 1 | moon | 1 | 00 | inline | "moon" (0.999895) | "moon" (0.998150) | "moon" (0.999881) | "moon" (0.997529) |
| R / 1 | moon | 1 | 00 | workspace | "moon" (0.998180) | "fish" (0.057054) | "moon" (0.999085) | "fish" (0.121790) |
| R / 2 | fish | 0 | 11 | inline | "fish" (0.999460) | "fish" (0.999707) | "fish" (0.999502) | "fish" (0.999691) |
| R / 2 | fish | 0 | 11 | workspace | "fish" (0.997618) | "fish" (0.998627) | "fish" (0.998047) | "fish" (0.998464) |
| R / 2 | fish | 1 | 01 | inline | "fish" (0.999309) | "fish" (0.999346) | "fish" (0.999489) | "fish" (0.999310) |
| R / 2 | fish | 1 | 01 | workspace | "fish" (0.997023) | "fish" (0.999164) | "fish" (0.997837) | "fish" (0.998720) |
| T / 1 | moon | 0 | 00 | inline | "moon" (0.999861) | "moon" (0.998331) | "moon" (0.999881) | "moon" (0.998565) |
| T / 1 | moon | 0 | 00 | workspace | "moon" (0.999625) | "moon" (0.888585) | "moon" (0.999477) | "fish" (0.426546) |
| T / 1 | moon | 1 | 10 | inline | "moon" (0.999527) | "moon" (0.999852) | "moon" (0.999412) | "moon" (0.999827) |
| T / 1 | moon | 1 | 10 | workspace | "moon" (0.998884) | "moon" (0.998510) | "moon" (0.999005) | "moon" (0.997766) |
| T / 2 | fish | 0 | 01 | inline | "fish" (0.999405) | "fish" (0.999049) | "fish" (0.999467) | "fish" (0.999185) |
| T / 2 | fish | 0 | 01 | workspace | "fish" (0.998463) | "fish" (0.998958) | "fish" (0.998118) | "fish" (0.999148) |
| T / 2 | fish | 1 | 11 | inline | "fish" (0.999463) | "fish" (0.999754) | "fish" (0.999499) | "fish" (0.999685) |
| T / 2 | fish | 1 | 11 | workspace | "fish" (0.998423) | "fish" (0.998668) | "fish" (0.997826) | "fish" (0.998854) |

## s2.2.01101000

```text
Train 364 stops at platform F.
Train 541 stops at platform G.
Platform F: fish, tree.
Platform G: fish, stone.
```

| Platform / slot | Gold | Flip | Site | Route | 00 | 01 | 10 | 11 |
|---|---|---|---|---|---|---|---|---|
| F / 1 | fish | 0 | 00 | inline | "fish" (0.998222) | "fish" (0.991194) | "fish" (0.998677) | "fish" (0.991741) |
| F / 1 | fish | 0 | 00 | workspace | "fish" (0.963744) | "fish" (0.962690) | "fish" (0.970774) | "fish" (0.816328) |
| F / 1 | fish | 1 | 10 | inline | "fish" (0.467945) | "tree" (0.011099) | "tree" (0.278425) | "tree" (0.020470) |
| F / 1 | fish | 1 | 10 | workspace | "fish" (0.991392) | "fish" (0.990177) | "fish" (0.989701) | "fish" (0.981440) |
| F / 2 | tree | 0 | 01 | inline | "tree" (0.998890) | "tree" (0.999143) | "tree" (0.998918) | "Tree" (0.999050) |
| F / 2 | tree | 0 | 01 | workspace | "Tree" (0.993593) | "Tree" (0.998893) | "Tree" (0.993375) | "Tree" (0.999107) |
| F / 2 | tree | 1 | 11 | inline | "Tree" (0.998920) | "Tree" (0.999586) | "Tree" (0.999113) | "Tree" (0.999619) |
| F / 2 | tree | 1 | 11 | workspace | "Tree" (0.998946) | "Tree" (0.999346) | "Tree" (0.998859) | "Tree" (0.999428) |
| G / 1 | fish | 0 | 10 | inline | "stone" (0.000867) | "stone" (0.041085) | "stone" (0.000472) | "stone" (0.036349) |
| G / 1 | fish | 0 | 10 | workspace | "stone" (0.353876) | "Stone" (0.117984) | "stone" (0.315441) | "Stone" (0.305262) |
| G / 1 | fish | 1 | 00 | inline | "fish" (0.998963) | "stone" (0.170528) | "fish" (0.998359) | "fish" (0.496038) |
| G / 1 | fish | 1 | 00 | workspace | "fish" (0.974129) | "stone" (0.006031) | "fish" (0.978823) | "stone" (0.063395) |
| G / 2 | stone | 0 | 11 | inline | "stone" (0.999623) | "stone" (0.999496) | "stone" (0.999496) | "stone" (0.999521) |
| G / 2 | stone | 0 | 11 | workspace | "Stone" (0.998500) | "Stone" (0.998696) | "Stone" (0.998657) | "Stone" (0.998435) |
| G / 2 | stone | 1 | 01 | inline | "stone" (0.999246) | "stone" (0.999395) | "stone" (0.999257) | "stone" (0.999389) |
| G / 2 | stone | 1 | 01 | workspace | "stone" (0.991082) | "Stone" (0.996513) | "stone" (0.991021) | "Stone" (0.996314) |

## s2.2.01101001

```text
Train 364 stops at platform F.
Train 541 stops at platform G.
Platform F: fish, tree.
Platform G: moon, stone.
```

| Platform / slot | Gold | Flip | Site | Route | 00 | 01 | 10 | 11 |
|---|---|---|---|---|---|---|---|---|
| F / 1 | fish | 0 | 00 | inline | "fish" (0.998253) | "fish" (0.993817) | "fish" (0.998808) | "fish" (0.994963) |
| F / 1 | fish | 0 | 00 | workspace | "fish" (0.987565) | "fish" (0.956297) | "fish" (0.987597) | "fish" (0.952537) |
| F / 1 | fish | 1 | 10 | inline | "fish" (0.993016) | "fish" (0.989502) | "fish" (0.995033) | "fish" (0.989348) |
| F / 1 | fish | 1 | 10 | workspace | "fish" (0.993167) | "fish" (0.996009) | "fish" (0.993081) | "Fish" (0.995923) |
| F / 2 | tree | 0 | 01 | inline | "tree" (0.998412) | "tree" (0.999199) | "tree" (0.998446) | "tree" (0.999087) |
| F / 2 | tree | 0 | 01 | workspace | "tree" (0.986155) | "tree" (0.996801) | "Tree" (0.986242) | "Tree" (0.996950) |
| F / 2 | tree | 1 | 11 | inline | "tree" (0.996811) | "tree" (0.998026) | "tree" (0.997088) | "tree" (0.998166) |
| F / 2 | tree | 1 | 11 | workspace | "Tree" (0.921817) | "fish" (0.231624) | "Tree" (0.919584) | "fish" (0.301826) |
| G / 1 | moon | 0 | 10 | inline | "moon" (0.999719) | "moon" (0.998888) | "moon" (0.999683) | "moon" (0.998637) |
| G / 1 | moon | 0 | 10 | workspace | "moon" (0.998665) | "Moon" (0.998199) | "moon" (0.999064) | "moon" (0.997335) |
| G / 1 | moon | 1 | 00 | inline | "moon" (0.999810) | "moon" (0.997138) | "moon" (0.999806) | "moon" (0.998326) |
| G / 1 | moon | 1 | 00 | workspace | "moon" (0.997232) | "moon" (0.871308) | "moon" (0.997647) | "moon" (0.979086) |
| G / 2 | stone | 0 | 11 | inline | "stone" (0.982744) | "stone" (0.996191) | "stone" (0.972973) | "stone" (0.993884) |
| G / 2 | stone | 0 | 11 | workspace | "moon" (0.280872) | "moon" (0.446755) | "moon" (0.390322) | "moon" (0.225097) |
| G / 2 | stone | 1 | 01 | inline | "stone" (0.998234) | "stone" (0.997946) | "stone" (0.997948) | "stone" (0.998116) |
| G / 2 | stone | 1 | 01 | workspace | "stone" (0.930320) | "stone" (0.988144) | "stone" (0.930206) | "stone" (0.985419) |

## s2.2.01101010

```text
Train 364 stops at platform F.
Train 541 stops at platform G.
Platform F: moon, tree.
Platform G: fish, stone.
```

| Platform / slot | Gold | Flip | Site | Route | 00 | 01 | 10 | 11 |
|---|---|---|---|---|---|---|---|---|
| F / 1 | moon | 0 | 00 | inline | "moon" (0.999689) | "moon" (0.977176) | "moon" (0.999754) | "moon" (0.907276) |
| F / 1 | moon | 0 | 00 | workspace | "moon" (0.997845) | "tree" (0.159644) | "moon" (0.997875) | "Tree" (0.083986) |
| F / 1 | moon | 1 | 10 | inline | "moon" (0.999656) | "moon" (0.997613) | "moon" (0.999706) | "moon" (0.997654) |
| F / 1 | moon | 1 | 10 | workspace | "moon" (0.989005) | "moon" (0.997514) | "moon" (0.994092) | "Moon" (0.996853) |
| F / 2 | tree | 0 | 01 | inline | "tree" (0.998995) | "tree" (0.997647) | "tree" (0.999143) | "tree" (0.997855) |
| F / 2 | tree | 0 | 01 | workspace | "tree" (0.994946) | "Tree" (0.997528) | "tree" (0.993473) | "Tree" (0.998108) |
| F / 2 | tree | 1 | 11 | inline | "tree" (0.988702) | "tree" (0.996714) | "tree" (0.990223) | "tree" (0.997986) |
| F / 2 | tree | 1 | 11 | workspace | "tree" (0.992940) | "Tree" (0.953284) | "tree" (0.992162) | "Tree" (0.981850) |
| G / 1 | fish | 0 | 10 | inline | "fish" (0.997569) | "fish" (0.989978) | "fish" (0.995104) | "fish" (0.993706) |
| G / 1 | fish | 0 | 10 | workspace | "fish" (0.998601) | "Fish" (0.997092) | "fish" (0.998640) | "fish" (0.997332) |
| G / 1 | fish | 1 | 00 | inline | "fish" (0.998262) | "fish" (0.994682) | "fish" (0.998164) | "fish" (0.996059) |
| G / 1 | fish | 1 | 00 | workspace | "fish" (0.987811) | "stone" (0.452192) | "fish" (0.990866) | "fish" (0.931137) |
| G / 2 | stone | 0 | 11 | inline | "stone" (0.999042) | "stone" (0.999041) | "stone" (0.999093) | "stone" (0.999205) |
| G / 2 | stone | 0 | 11 | workspace | "stone" (0.945503) | "fish" (0.331333) | "stone" (0.964754) | "fish" (0.253465) |
| G / 2 | stone | 1 | 01 | inline | "stone" (0.998989) | "stone" (0.999561) | "stone" (0.999081) | "stone" (0.999584) |
| G / 2 | stone | 1 | 01 | workspace | "stone" (0.965340) | "stone" (0.990893) | "stone" (0.972269) | "stone" (0.989908) |

## s2.2.01101011

```text
Train 364 stops at platform F.
Train 541 stops at platform G.
Platform F: moon, tree.
Platform G: moon, stone.
```

| Platform / slot | Gold | Flip | Site | Route | 00 | 01 | 10 | 11 |
|---|---|---|---|---|---|---|---|---|
| F / 1 | moon | 0 | 00 | inline | "moon" (0.980426) | "tree" (0.001244) | "moon" (0.992629) | "tree" (0.000990) |
| F / 1 | moon | 0 | 00 | workspace | "moon" (0.580084) | "moon" (0.995588) | "moon" (0.875501) | "moon" (0.627008) |
| F / 1 | moon | 1 | 10 | inline | "tree" (0.019226) | "tree" (0.000108) | "tree" (0.013054) | "tree" (0.000096) |
| F / 1 | moon | 1 | 10 | workspace | "moon" (0.998134) | "Moon" (0.982275) | "moon" (0.998317) | "Moon" (0.951937) |
| F / 2 | tree | 0 | 01 | inline | "tree" (0.999339) | "tree" (0.998896) | "tree" (0.999417) | "tree" (0.999059) |
| F / 2 | tree | 0 | 01 | workspace | "tree" (0.997799) | "Tree" (0.999015) | "tree" (0.997199) | "Tree" (0.998993) |
| F / 2 | tree | 1 | 11 | inline | "tree" (0.999296) | "tree" (0.999415) | "tree" (0.999422) | "tree" (0.999518) |
| F / 2 | tree | 1 | 11 | workspace | "Tree" (0.998726) | "Tree" (0.999346) | "Tree" (0.998681) | "Tree" (0.999426) |
| G / 1 | moon | 0 | 10 | inline | "stone" (0.002562) | "stone" (0.465684) | "stone" (0.003878) | "moon" (0.677702) |
| G / 1 | moon | 0 | 10 | workspace | "moon" (0.986540) | "Moon" (0.937535) | "moon" (0.983758) | "Moon" (0.909864) |
| G / 1 | moon | 1 | 00 | inline | "moon" (0.999719) | "stone" (0.108162) | "moon" (0.999711) | "moon" (0.810542) |
| G / 1 | moon | 1 | 00 | workspace | "moon" (0.807777) | "Stone" (0.198586) | "moon" (0.802752) | "moon" (0.817566) |
| G / 2 | stone | 0 | 11 | inline | "stone" (0.999470) | "stone" (0.999337) | "stone" (0.999336) | "stone" (0.999232) |
| G / 2 | stone | 0 | 11 | workspace | "stone" (0.999098) | "stone" (0.998703) | "stone" (0.999207) | "stone" (0.998687) |
| G / 2 | stone | 1 | 01 | inline | "stone" (0.998581) | "stone" (0.998396) | "stone" (0.998679) | "stone" (0.998326) |
| G / 2 | stone | 1 | 01 | workspace | "stone" (0.991483) | "stone" (0.996635) | "stone" (0.992585) | "stone" (0.995444) |

## s2.2.01101100

```text
Train 364 stops at platform F.
Train 541 stops at platform G.
Platform F: fish, tree.
Platform G: fish, tree.
```

| Platform / slot | Gold | Flip | Site | Route | 00 | 01 | 10 | 11 |
|---|---|---|---|---|---|---|---|---|
| F / 1 | fish | 0 | 00 | inline | "fish" (0.998245) | "fish" (0.988990) | "fish" (0.998651) | "fish" (0.988722) |
| F / 1 | fish | 0 | 00 | workspace | "fish" (0.991857) | "fish" (0.986412) | "fish" (0.989958) | "fish" (0.980137) |
| F / 1 | fish | 1 | 10 | inline | "fish" (0.996418) | "fish" (0.997023) | "fish" (0.997487) | "fish" (0.997378) |
| F / 1 | fish | 1 | 10 | workspace | "fish" (0.993849) | "fish" (0.990738) | "fish" (0.994511) | "fish" (0.989304) |
| F / 2 | tree | 0 | 01 | inline | "Tree" (0.997494) | "Tree" (0.997932) | "Tree" (0.997836) | "Tree" (0.998290) |
| F / 2 | tree | 0 | 01 | workspace | "Tree" (0.998013) | "Tree" (0.999234) | "Tree" (0.998166) | "Tree" (0.999179) |
| F / 2 | tree | 1 | 11 | inline | "Tree" (0.997686) | "Tree" (0.998861) | "Tree" (0.998055) | "Tree" (0.999015) |
| F / 2 | tree | 1 | 11 | workspace | "Tree" (0.999149) | "Tree" (0.999282) | "Tree" (0.999028) | "Tree" (0.999283) |
| G / 1 | fish | 0 | 10 | inline | "fish" (0.998166) | "fish" (0.997950) | "fish" (0.997618) | "fish" (0.997300) |
| G / 1 | fish | 0 | 10 | workspace | "Fish" (0.992230) | "Fish" (0.903530) | "fish" (0.993567) | "fish" (0.927513) |
| G / 1 | fish | 1 | 00 | inline | "fish" (0.998263) | "fish" (0.958386) | "fish" (0.997908) | "fish" (0.963783) |
| G / 1 | fish | 1 | 00 | workspace | "fish" (0.986154) | "Tree" (0.105167) | "fish" (0.987142) | "Tree" (0.292039) |
| G / 2 | tree | 0 | 11 | inline | "Tree" (0.998630) | "Tree" (0.999020) | "Tree" (0.997916) | "Tree" (0.998600) |
| G / 2 | tree | 0 | 11 | workspace | "Tree" (0.999323) | "Tree" (0.998982) | "Tree" (0.999254) | "Tree" (0.999050) |
| G / 2 | tree | 1 | 01 | inline | "Tree" (0.998318) | "Tree" (0.998038) | "Tree" (0.998263) | "Tree" (0.997987) |
| G / 2 | tree | 1 | 01 | workspace | "Tree" (0.998836) | "Tree" (0.998443) | "Tree" (0.998796) | "Tree" (0.998527) |

## s2.2.01101101

```text
Train 364 stops at platform F.
Train 541 stops at platform G.
Platform F: fish, tree.
Platform G: moon, tree.
```

| Platform / slot | Gold | Flip | Site | Route | 00 | 01 | 10 | 11 |
|---|---|---|---|---|---|---|---|---|
| F / 1 | fish | 0 | 00 | inline | "fish" (0.998116) | "fish" (0.993782) | "fish" (0.998684) | "fish" (0.993606) |
| F / 1 | fish | 0 | 00 | workspace | "fish" (0.989441) | "fish" (0.988066) | "fish" (0.988879) | "fish" (0.990462) |
| F / 1 | fish | 1 | 10 | inline | "fish" (0.997884) | "fish" (0.996654) | "fish" (0.998663) | "fish" (0.998107) |
| F / 1 | fish | 1 | 10 | workspace | "fish" (0.997047) | "Fish" (0.999061) | "fish" (0.996390) | "Fish" (0.998919) |
| F / 2 | tree | 0 | 01 | inline | "tree" (0.997805) | "tree" (0.999218) | "tree" (0.998022) | "tree" (0.999139) |
| F / 2 | tree | 0 | 01 | workspace | "Tree" (0.978972) | "Tree" (0.995300) | "Tree" (0.977919) | "Tree" (0.995570) |
| F / 2 | tree | 1 | 11 | inline | "tree" (0.990987) | "tree" (0.759225) | "tree" (0.992913) | "tree" (0.882049) |
| F / 2 | tree | 1 | 11 | workspace | "fish" (0.071131) | "fish" (0.000210) | "fish" (0.032443) | "fish" (0.000224) |
| G / 1 | moon | 0 | 10 | inline | "moon" (0.999633) | "moon" (0.999166) | "moon" (0.999596) | "moon" (0.999162) |
| G / 1 | moon | 0 | 10 | workspace | "moon" (0.998892) | "Moon" (0.998631) | "moon" (0.998880) | "Moon" (0.997990) |
| G / 1 | moon | 1 | 00 | inline | "moon" (0.999773) | "moon" (0.997223) | "moon" (0.999724) | "moon" (0.996756) |
| G / 1 | moon | 1 | 00 | workspace | "moon" (0.997731) | "Tree" (0.256173) | "moon" (0.997966) | "moon" (0.650395) |
| G / 2 | tree | 0 | 11 | inline | "moon" (0.157901) | "moon" (0.094094) | "moon" (0.009194) | "moon" (0.035262) |
| G / 2 | tree | 0 | 11 | workspace | "moon" (0.000028) | "moon" (0.000059) | "moon" (0.000024) | "moon" (0.000087) |
| G / 2 | tree | 1 | 01 | inline | "tree" (0.997554) | "tree" (0.995387) | "tree" (0.997671) | "tree" (0.994918) |
| G / 2 | tree | 1 | 01 | workspace | "Tree" (0.993236) | "Tree" (0.996202) | "tree" (0.993295) | "Tree" (0.996470) |

## s2.2.01101110

```text
Train 364 stops at platform F.
Train 541 stops at platform G.
Platform F: moon, tree.
Platform G: fish, tree.
```

| Platform / slot | Gold | Flip | Site | Route | 00 | 01 | 10 | 11 |
|---|---|---|---|---|---|---|---|---|
| F / 1 | moon | 0 | 00 | inline | "moon" (0.999779) | "moon" (0.987188) | "moon" (0.999818) | "moon" (0.899131) |
| F / 1 | moon | 0 | 00 | workspace | "moon" (0.998242) | "moon" (0.679348) | "moon" (0.998286) | "moon" (0.429157) |
| F / 1 | moon | 1 | 10 | inline | "moon" (0.999751) | "moon" (0.998843) | "moon" (0.999752) | "moon" (0.998918) |
| F / 1 | moon | 1 | 10 | workspace | "moon" (0.999520) | "moon" (0.999257) | "moon" (0.999367) | "Moon" (0.999327) |
| F / 2 | tree | 0 | 01 | inline | "tree" (0.998846) | "tree" (0.998057) | "tree" (0.998783) | "tree" (0.998257) |
| F / 2 | tree | 0 | 01 | workspace | "tree" (0.990856) | "Tree" (0.997913) | "tree" (0.990354) | "Tree" (0.998111) |
| F / 2 | tree | 1 | 11 | inline | "moon" (0.135557) | "moon" (0.000731) | "tree" (0.685454) | "moon" (0.059899) |
| F / 2 | tree | 1 | 11 | workspace | "moon" (0.000100) | "moon" (0.000029) | "moon" (0.000197) | "moon" (0.000044) |
| G / 1 | fish | 0 | 10 | inline | "fish" (0.998878) | "fish" (0.998088) | "fish" (0.998280) | "fish" (0.997889) |
| G / 1 | fish | 0 | 10 | workspace | "fish" (0.998504) | "Fish" (0.998644) | "fish" (0.998551) | "Fish" (0.998500) |
| G / 1 | fish | 1 | 00 | inline | "fish" (0.998030) | "fish" (0.985382) | "fish" (0.997478) | "fish" (0.988294) |
| G / 1 | fish | 1 | 00 | workspace | "fish" (0.987822) | "fish" (0.920677) | "fish" (0.988694) | "fish" (0.945411) |
| G / 2 | tree | 0 | 11 | inline | "fish" (0.342157) | "tree" (0.915102) | "tree" (0.773434) | "tree" (0.836484) |
| G / 2 | tree | 0 | 11 | workspace | "fish" (0.006433) | "fish" (0.000110) | "fish" (0.014788) | "fish" (0.000146) |
| G / 2 | tree | 1 | 01 | inline | "tree" (0.996296) | "Tree" (0.997744) | "tree" (0.995825) | "tree" (0.997879) |
| G / 2 | tree | 1 | 01 | workspace | "Tree" (0.986010) | "Tree" (0.992033) | "Tree" (0.983453) | "Tree" (0.992636) |

## s2.2.01101111

```text
Train 364 stops at platform F.
Train 541 stops at platform G.
Platform F: moon, tree.
Platform G: moon, tree.
```

| Platform / slot | Gold | Flip | Site | Route | 00 | 01 | 10 | 11 |
|---|---|---|---|---|---|---|---|---|
| F / 1 | moon | 0 | 00 | inline | "moon" (0.999391) | "tree" (0.312913) | "moon" (0.999479) | "tree" (0.146803) |
| F / 1 | moon | 0 | 00 | workspace | "moon" (0.998187) | "moon" (0.998513) | "moon" (0.998079) | "moon" (0.997083) |
| F / 1 | moon | 1 | 10 | inline | "moon" (0.999187) | "moon" (0.999459) | "moon" (0.999190) | "moon" (0.999317) |
| F / 1 | moon | 1 | 10 | workspace | "moon" (0.998673) | "moon" (0.997958) | "moon" (0.998674) | "moon" (0.997901) |
| F / 2 | tree | 0 | 01 | inline | "tree" (0.999052) | "tree" (0.997662) | "tree" (0.999157) | "tree" (0.998303) |
| F / 2 | tree | 0 | 01 | workspace | "tree" (0.997385) | "Tree" (0.998463) | "Tree" (0.997167) | "Tree" (0.998346) |
| F / 2 | tree | 1 | 11 | inline | "tree" (0.997502) | "tree" (0.998259) | "tree" (0.997959) | "tree" (0.998592) |
| F / 2 | tree | 1 | 11 | workspace | "Tree" (0.997406) | "Tree" (0.998233) | "Tree" (0.997051) | "Tree" (0.998011) |
| G / 1 | moon | 0 | 10 | inline | "moon" (0.999507) | "moon" (0.999589) | "moon" (0.999203) | "moon" (0.999480) |
| G / 1 | moon | 0 | 10 | workspace | "moon" (0.998532) | "Moon" (0.995044) | "moon" (0.998807) | "Moon" (0.995562) |
| G / 1 | moon | 1 | 00 | inline | "moon" (0.999422) | "moon" (0.585798) | "moon" (0.999421) | "moon" (0.975015) |
| G / 1 | moon | 1 | 00 | workspace | "moon" (0.995461) | "moon" (0.922000) | "moon" (0.994930) | "moon" (0.968988) |
| G / 2 | tree | 0 | 11 | inline | "tree" (0.998230) | "tree" (0.998457) | "tree" (0.998032) | "tree" (0.998707) |
| G / 2 | tree | 0 | 11 | workspace | "Tree" (0.998374) | "Tree" (0.997552) | "Tree" (0.998367) | "Tree" (0.998068) |
| G / 2 | tree | 1 | 01 | inline | "tree" (0.998203) | "tree" (0.992554) | "tree" (0.998300) | "tree" (0.993356) |
| G / 2 | tree | 1 | 01 | workspace | "Tree" (0.998322) | "Tree" (0.997427) | "Tree" (0.998182) | "Tree" (0.997344) |

## s2.3.11011000

```text
Train 326 stops at platform M.
Train 587 stops at platform W.
Platform W: fish, moon.
Platform M: moon, stone.
```

| Platform / slot | Gold | Flip | Site | Route | 00 | 01 | 10 | 11 |
|---|---|---|---|---|---|---|---|---|
| M / 1 | moon | 0 | 10 | inline | "moon" (0.999305) | "Moon" (0.999559) | "moon" (0.999274) | "moon" (0.999422) |
| M / 1 | moon | 0 | 10 | workspace | "moon" (0.999248) | "Moon" (0.999543) | "Moon" (0.999027) | "Moon" (0.999567) |
| M / 1 | moon | 1 | 00 | inline | "moon" (0.999948) | "moon" (0.996694) | "moon" (0.999945) | "moon" (0.839258) |
| M / 1 | moon | 1 | 00 | workspace | "moon" (0.964024) | "Stone" (0.522359) | "moon" (0.946696) | "Stone" (0.438866) |
| M / 2 | stone | 0 | 11 | inline | "moon" (0.119114) | "moon" (0.030968) | "moon" (0.148162) | "moon" (0.023906) |
| M / 2 | stone | 0 | 11 | workspace | "moon" (0.001558) | "moon" (0.041418) | "moon" (0.001375) | "moon" (0.015078) |
| M / 2 | stone | 1 | 01 | inline | "stone" (0.998636) | "stone" (0.998963) | "stone" (0.998581) | "stone" (0.999346) |
| M / 2 | stone | 1 | 01 | workspace | "stone" (0.890466) | "stone" (0.951982) | "stone" (0.880864) | "stone" (0.974190) |
| W / 1 | fish | 0 | 00 | inline | "fish" (0.996370) | "fish" (0.994929) | "fish" (0.996726) | "fish" (0.993431) |
| W / 1 | fish | 0 | 00 | workspace | "fish" (0.988535) | "moon" (0.040134) | "fish" (0.987342) | "moon" (0.019652) |
| W / 1 | fish | 1 | 10 | inline | "fish" (0.997386) | "fish" (0.666247) | "fish" (0.997058) | "moon" (0.335447) |
| W / 1 | fish | 1 | 10 | workspace | "fish" (0.998458) | "fish" (0.997341) | "fish" (0.998568) | "fish" (0.997454) |
| W / 2 | moon | 0 | 01 | inline | "moon" (0.999906) | "moon" (0.999951) | "moon" (0.999921) | "moon" (0.999942) |
| W / 2 | moon | 0 | 01 | workspace | "moon" (0.998072) | "moon" (0.998543) | "moon" (0.997763) | "moon" (0.999100) |
| W / 2 | moon | 1 | 11 | inline | "moon" (0.999875) | "moon" (0.999853) | "moon" (0.999938) | "moon" (0.999915) |
| W / 2 | moon | 1 | 11 | workspace | "fish" (0.018423) | "fish" (0.002254) | "fish" (0.023705) | "fish" (0.001475) |

## s2.3.11011001

```text
Train 326 stops at platform M.
Train 587 stops at platform W.
Platform W: fish, tree.
Platform M: moon, stone.
```

| Platform / slot | Gold | Flip | Site | Route | 00 | 01 | 10 | 11 |
|---|---|---|---|---|---|---|---|---|
| M / 1 | moon | 0 | 10 | inline | "moon" (0.999758) | "moon" (0.999279) | "moon" (0.999808) | "moon" (0.998908) |
| M / 1 | moon | 0 | 10 | workspace | "moon" (0.999741) | "Moon" (0.999434) | "moon" (0.999723) | "Moon" (0.999339) |
| M / 1 | moon | 1 | 00 | inline | "moon" (0.999899) | "moon" (0.999453) | "moon" (0.999893) | "moon" (0.998814) |
| M / 1 | moon | 1 | 00 | workspace | "moon" (0.996898) | "Moon" (0.862556) | "moon" (0.994418) | "Moon" (0.829612) |
| M / 2 | stone | 0 | 11 | inline | "stone" (0.834567) | "stone" (0.781871) | "stone" (0.650875) | "stone" (0.867409) |
| M / 2 | stone | 0 | 11 | workspace | "moon" (0.006965) | "moon" (0.028000) | "moon" (0.011261) | "moon" (0.015882) |
| M / 2 | stone | 1 | 01 | inline | "stone" (0.999014) | "stone" (0.999125) | "stone" (0.999094) | "stone" (0.999237) |
| M / 2 | stone | 1 | 01 | workspace | "stone" (0.991758) | "stone" (0.997840) | "stone" (0.993450) | "stone" (0.997838) |
| W / 1 | fish | 0 | 00 | inline | "fish" (0.995573) | "fish" (0.995370) | "fish" (0.995832) | "fish" (0.995265) |
| W / 1 | fish | 0 | 00 | workspace | "fish" (0.991603) | "tree" (0.419001) | "fish" (0.990544) | "tree" (0.428199) |
| W / 1 | fish | 1 | 10 | inline | "fish" (0.994598) | "fish" (0.988631) | "fish" (0.994042) | "fish" (0.985623) |
| W / 1 | fish | 1 | 10 | workspace | "fish" (0.985180) | "Fish" (0.981388) | "fish" (0.983986) | "Fish" (0.993040) |
| W / 2 | tree | 0 | 01 | inline | "tree" (0.997512) | "tree" (0.999423) | "tree" (0.997947) | "tree" (0.999274) |
| W / 2 | tree | 0 | 01 | workspace | "tree" (0.990399) | "tree" (0.997019) | "tree" (0.990425) | "tree" (0.997308) |
| W / 2 | tree | 1 | 11 | inline | "tree" (0.998344) | "tree" (0.999658) | "tree" (0.998036) | "tree" (0.999591) |
| W / 2 | tree | 1 | 11 | workspace | "Tree" (0.990247) | "Tree" (0.777521) | "Tree" (0.993496) | "Tree" (0.573544) |

## s2.3.11011010

```text
Train 326 stops at platform M.
Train 587 stops at platform W.
Platform W: fish, moon.
Platform M: tree, stone.
```

| Platform / slot | Gold | Flip | Site | Route | 00 | 01 | 10 | 11 |
|---|---|---|---|---|---|---|---|---|
| M / 1 | tree | 0 | 10 | inline | "Tree" (0.985404) | "Tree" (0.985964) | "Tree" (0.985451) | "Tree" (0.977555) |
| M / 1 | tree | 0 | 10 | workspace | "Tree" (0.998696) | "Tree" (0.998821) | "Tree" (0.998552) | "Tree" (0.998860) |
| M / 1 | tree | 1 | 00 | inline | "tree" (0.997609) | "Stone" (0.090151) | "tree" (0.997204) | "stone" (0.259516) |
| M / 1 | tree | 1 | 00 | workspace | "Tree" (0.994660) | "Stone" (0.054730) | "Tree" (0.995527) | "Tree" (0.631080) |
| M / 2 | stone | 0 | 11 | inline | "stone" (0.999035) | "stone" (0.997959) | "stone" (0.998817) | "stone" (0.998105) |
| M / 2 | stone | 0 | 11 | workspace | "stone" (0.602618) | "Stone" (0.948927) | "stone" (0.892723) | "Stone" (0.888787) |
| M / 2 | stone | 1 | 01 | inline | "stone" (0.999372) | "stone" (0.999540) | "stone" (0.999534) | "stone" (0.999480) |
| M / 2 | stone | 1 | 01 | workspace | "stone" (0.988006) | "Stone" (0.998100) | "stone" (0.987963) | "Stone" (0.997595) |
| W / 1 | fish | 0 | 00 | inline | "fish" (0.993275) | "moon" (0.141006) | "fish" (0.990952) | "Moon" (0.049304) |
| W / 1 | fish | 0 | 00 | workspace | "fish" (0.988596) | "moon" (0.001928) | "fish" (0.988903) | "moon" (0.001326) |
| W / 1 | fish | 1 | 10 | inline | "fish" (0.994894) | "fish" (0.805376) | "fish" (0.995563) | "fish" (0.544692) |
| W / 1 | fish | 1 | 10 | workspace | "Fish" (0.995147) | "Moon" (0.485137) | "Fish" (0.995869) | "Moon" (0.451558) |
| W / 2 | moon | 0 | 01 | inline | "moon" (0.999945) | "moon" (0.999917) | "moon" (0.999948) | "moon" (0.999907) |
| W / 2 | moon | 0 | 01 | workspace | "moon" (0.998936) | "moon" (0.999375) | "moon" (0.998904) | "moon" (0.999422) |
| W / 2 | moon | 1 | 11 | inline | "moon" (0.999867) | "moon" (0.999923) | "moon" (0.999906) | "moon" (0.999919) |
| W / 2 | moon | 1 | 11 | workspace | "Moon" (0.998997) | "Moon" (0.993350) | "Moon" (0.998941) | "Moon" (0.994554) |

## s2.3.11011011

```text
Train 326 stops at platform M.
Train 587 stops at platform W.
Platform W: fish, tree.
Platform M: tree, stone.
```

| Platform / slot | Gold | Flip | Site | Route | 00 | 01 | 10 | 11 |
|---|---|---|---|---|---|---|---|---|
| M / 1 | tree | 0 | 10 | inline | "Tree" (0.994430) | "Tree" (0.997036) | "Tree" (0.992936) | "Tree" (0.996308) |
| M / 1 | tree | 0 | 10 | workspace | "Tree" (0.998860) | "Tree" (0.999217) | "Tree" (0.998715) | "Tree" (0.999145) |
| M / 1 | tree | 1 | 00 | inline | "tree" (0.997794) | "Stone" (0.006020) | "tree" (0.997124) | "Stone" (0.003241) |
| M / 1 | tree | 1 | 00 | workspace | "Tree" (0.993972) | "Stone" (0.004142) | "Tree" (0.994613) | "Stone" (0.013474) |
| M / 2 | stone | 0 | 11 | inline | "stone" (0.994608) | "stone" (0.999008) | "stone" (0.994365) | "stone" (0.998091) |
| M / 2 | stone | 0 | 11 | workspace | "Tree" (0.007957) | "Stone" (0.844740) | "Tree" (0.015720) | "Stone" (0.567195) |
| M / 2 | stone | 1 | 01 | inline | "stone" (0.998196) | "stone" (0.999699) | "stone" (0.997960) | "stone" (0.999661) |
| M / 2 | stone | 1 | 01 | workspace | "stone" (0.994183) | "Stone" (0.998895) | "stone" (0.992862) | "Stone" (0.998864) |
| W / 1 | fish | 0 | 00 | inline | "fish" (0.997247) | "fish" (0.998841) | "fish" (0.997839) | "Fish" (0.998823) |
| W / 1 | fish | 0 | 00 | workspace | "fish" (0.996238) | "fish" (0.995837) | "fish" (0.995969) | "fish" (0.995177) |
| W / 1 | fish | 1 | 10 | inline | "fish" (0.922458) | "Tree" (0.001569) | "fish" (0.978787) | "Tree" (0.000418) |
| W / 1 | fish | 1 | 10 | workspace | "Fish" (0.998929) | "Fish" (0.999308) | "Fish" (0.998997) | "Fish" (0.999231) |
| W / 2 | tree | 0 | 01 | inline | "tree" (0.989222) | "tree" (0.862418) | "tree" (0.992838) | "fish" (0.267610) |
| W / 2 | tree | 0 | 01 | workspace | "Tree" (0.995870) | "Tree" (0.998350) | "Tree" (0.994887) | "Tree" (0.998399) |
| W / 2 | tree | 1 | 11 | inline | "Tree" (0.997584) | "Tree" (0.999386) | "Tree" (0.996645) | "Tree" (0.999511) |
| W / 2 | tree | 1 | 11 | workspace | "Fish" (0.014380) | "Fish" (0.003720) | "Fish" (0.012948) | "Fish" (0.004903) |

## s2.3.11011100

```text
Train 326 stops at platform M.
Train 587 stops at platform W.
Platform W: stone, moon.
Platform M: moon, stone.
```

| Platform / slot | Gold | Flip | Site | Route | 00 | 01 | 10 | 11 |
|---|---|---|---|---|---|---|---|---|
| M / 1 | moon | 0 | 10 | inline | "moon" (0.990250) | "Moon" (0.995073) | "moon" (0.990474) | "Moon" (0.993661) |
| M / 1 | moon | 0 | 10 | workspace | "Moon" (0.998112) | "Moon" (0.999874) | "Moon" (0.998731) | "Moon" (0.999890) |
| M / 1 | moon | 1 | 00 | inline | "moon" (0.999937) | "Moon" (0.999491) | "moon" (0.999924) | "moon" (0.999460) |
| M / 1 | moon | 1 | 00 | workspace | "Moon" (0.998237) | "Moon" (0.654028) | "Moon" (0.997790) | "Moon" (0.656856) |
| M / 2 | stone | 0 | 11 | inline | "stone" (0.526198) | "moon" (0.015503) | "moon" (0.267209) | "moon" (0.005873) |
| M / 2 | stone | 0 | 11 | workspace | "moon" (0.006590) | "Moon" (0.000081) | "Moon" (0.001529) | "Moon" (0.000050) |
| M / 2 | stone | 1 | 01 | inline | "stone" (0.995853) | "stone" (0.994879) | "stone" (0.991719) | "stone" (0.997615) |
| M / 2 | stone | 1 | 01 | workspace | "stone" (0.993214) | "Stone" (0.995451) | "stone" (0.993102) | "Stone" (0.996166) |
| W / 1 | stone | 0 | 00 | inline | "stone" (0.998764) | "stone" (0.995519) | "stone" (0.998907) | "Stone" (0.996428) |
| W / 1 | stone | 0 | 00 | workspace | "Stone" (0.994417) | "Moon" (0.002475) | "Stone" (0.994926) | "Moon" (0.003162) |
| W / 1 | stone | 1 | 10 | inline | "moon" (0.119932) | "stone" (0.827398) | "stone" (0.519059) | "stone" (0.789836) |
| W / 1 | stone | 1 | 10 | workspace | "Stone" (0.984576) | "stone" (0.964101) | "Stone" (0.986872) | "Stone" (0.967576) |
| W / 2 | moon | 0 | 01 | inline | "moon" (0.999855) | "moon" (0.999948) | "moon" (0.999874) | "moon" (0.999949) |
| W / 2 | moon | 0 | 01 | workspace | "Moon" (0.999571) | "Moon" (0.999564) | "Moon" (0.999491) | "Moon" (0.999475) |
| W / 2 | moon | 1 | 11 | inline | "moon" (0.999296) | "moon" (0.998699) | "moon" (0.999011) | "moon" (0.998387) |
| W / 2 | moon | 1 | 11 | workspace | "stone" (0.044008) | "stone" (0.003271) | "stone" (0.096942) | "stone" (0.002958) |

## s2.3.11011101

```text
Train 326 stops at platform M.
Train 587 stops at platform W.
Platform W: stone, tree.
Platform M: moon, stone.
```

| Platform / slot | Gold | Flip | Site | Route | 00 | 01 | 10 | 11 |
|---|---|---|---|---|---|---|---|---|
| M / 1 | moon | 0 | 10 | inline | "moon" (0.999215) | "Moon" (0.999510) | "moon" (0.999235) | "Moon" (0.999383) |
| M / 1 | moon | 0 | 10 | workspace | "Moon" (0.999500) | "Moon" (0.999455) | "Moon" (0.999486) | "Moon" (0.999533) |
| M / 1 | moon | 1 | 00 | inline | "moon" (0.999845) | "moon" (0.998982) | "moon" (0.999839) | "moon" (0.998985) |
| M / 1 | moon | 1 | 00 | workspace | "Moon" (0.998624) | "Moon" (0.603639) | "Moon" (0.998631) | "Moon" (0.576014) |
| M / 2 | stone | 0 | 11 | inline | "moon" (0.001318) | "Moon" (0.035458) | "moon" (0.000090) | "Moon" (0.010618) |
| M / 2 | stone | 0 | 11 | workspace | "Moon" (0.000001) | "Moon" (0.000014) | "Moon" (0.000001) | "Moon" (0.000012) |
| M / 2 | stone | 1 | 01 | inline | "stone" (0.997556) | "stone" (0.991064) | "stone" (0.996576) | "stone" (0.997441) |
| M / 2 | stone | 1 | 01 | workspace | "stone" (0.994169) | "Stone" (0.998093) | "stone" (0.994951) | "Stone" (0.997523) |
| W / 1 | stone | 0 | 00 | inline | "stone" (0.993919) | "stone" (0.991992) | "stone" (0.994500) | "stone" (0.994262) |
| W / 1 | stone | 0 | 00 | workspace | "Stone" (0.987223) | "Tree" (0.002318) | "Stone" (0.979830) | "Tree" (0.001606) |
| W / 1 | stone | 1 | 10 | inline | "tree" (0.029995) | "stone" (0.878059) | "tree" (0.071782) | "stone" (0.852385) |
| W / 1 | stone | 1 | 10 | workspace | "Tree" (0.137245) | "Tree" (0.483259) | "Tree" (0.110880) | "Tree" (0.293779) |
| W / 2 | tree | 0 | 01 | inline | "Tree" (0.996897) | "tree" (0.998470) | "Tree" (0.997198) | "tree" (0.974581) |
| W / 2 | tree | 0 | 01 | workspace | "Tree" (0.957445) | "Tree" (0.986127) | "Tree" (0.961139) | "Tree" (0.988018) |
| W / 2 | tree | 1 | 11 | inline | "tree" (0.998920) | "tree" (0.999735) | "tree" (0.999021) | "tree" (0.999723) |
| W / 2 | tree | 1 | 11 | workspace | "Tree" (0.996818) | "Tree" (0.995325) | "Tree" (0.997456) | "Tree" (0.997460) |

## s2.3.11011110

```text
Train 326 stops at platform M.
Train 587 stops at platform W.
Platform W: stone, moon.
Platform M: tree, stone.
```

| Platform / slot | Gold | Flip | Site | Route | 00 | 01 | 10 | 11 |
|---|---|---|---|---|---|---|---|---|
| M / 1 | tree | 0 | 10 | inline | "Tree" (0.983698) | "Tree" (0.993639) | "Tree" (0.983569) | "Tree" (0.992029) |
| M / 1 | tree | 0 | 10 | workspace | "Tree" (0.998733) | "Tree" (0.998967) | "Tree" (0.998681) | "Tree" (0.998838) |
| M / 1 | tree | 1 | 00 | inline | "tree" (0.996385) | "Tree" (0.987615) | "tree" (0.996346) | "tree" (0.992038) |
| M / 1 | tree | 1 | 00 | workspace | "Tree" (0.997197) | "Stone" (0.187326) | "Tree" (0.997350) | "Tree" (0.960281) |
| M / 2 | stone | 0 | 11 | inline | "stone" (0.967799) | "stone" (0.382049) | "stone" (0.939678) | "Tree" (0.269697) |
| M / 2 | stone | 0 | 11 | workspace | "Tree" (0.000007) | "Tree" (0.000036) | "Tree" (0.000023) | "Tree" (0.000021) |
| M / 2 | stone | 1 | 01 | inline | "stone" (0.997935) | "stone" (0.999078) | "stone" (0.997971) | "stone" (0.999060) |
| M / 2 | stone | 1 | 01 | workspace | "Stone" (0.996014) | "Stone" (0.998442) | "Stone" (0.996876) | "Stone" (0.998290) |
| W / 1 | stone | 0 | 00 | inline | "stone" (0.997268) | "moon" (0.006640) | "stone" (0.997666) | "Moon" (0.090123) |
| W / 1 | stone | 0 | 00 | workspace | "Stone" (0.876920) | "Moon" (0.000186) | "Stone" (0.875776) | "Moon" (0.000168) |
| W / 1 | stone | 1 | 10 | inline | "moon" (0.000389) | "Stone" (0.687266) | "moon" (0.001611) | "Stone" (0.698516) |
| W / 1 | stone | 1 | 10 | workspace | "Moon" (0.010208) | "Moon" (0.299175) | "Moon" (0.010143) | "Moon" (0.099802) |
| W / 2 | moon | 0 | 01 | inline | "moon" (0.999891) | "moon" (0.999902) | "moon" (0.999897) | "moon" (0.999867) |
| W / 2 | moon | 0 | 01 | workspace | "Moon" (0.997262) | "Moon" (0.999710) | "Moon" (0.997839) | "Moon" (0.999725) |
| W / 2 | moon | 1 | 11 | inline | "moon" (0.999900) | "moon" (0.999928) | "moon" (0.999942) | "moon" (0.999936) |
| W / 2 | moon | 1 | 11 | workspace | "Moon" (0.999603) | "Moon" (0.985663) | "Moon" (0.999698) | "Moon" (0.993400) |

## s2.3.11011111

```text
Train 326 stops at platform M.
Train 587 stops at platform W.
Platform W: stone, tree.
Platform M: tree, stone.
```

| Platform / slot | Gold | Flip | Site | Route | 00 | 01 | 10 | 11 |
|---|---|---|---|---|---|---|---|---|
| M / 1 | tree | 0 | 10 | inline | "Tree" (0.860184) | "Tree" (0.967789) | "Tree" (0.951687) | "Tree" (0.963862) |
| M / 1 | tree | 0 | 10 | workspace | "Tree" (0.996876) | "Tree" (0.998950) | "Tree" (0.997565) | "Tree" (0.998901) |
| M / 1 | tree | 1 | 00 | inline | "tree" (0.998419) | "Tree" (0.997008) | "tree" (0.998404) | "Tree" (0.995502) |
| M / 1 | tree | 1 | 00 | workspace | "Tree" (0.998100) | "Stone" (0.111224) | "Tree" (0.997894) | "Tree" (0.784917) |
| M / 2 | stone | 0 | 11 | inline | "stone" (0.995892) | "stone" (0.981468) | "stone" (0.992585) | "stone" (0.936803) |
| M / 2 | stone | 0 | 11 | workspace | "Tree" (0.083493) | "Tree" (0.004268) | "Tree" (0.019707) | "Tree" (0.000746) |
| M / 2 | stone | 1 | 01 | inline | "stone" (0.991442) | "stone" (0.999750) | "stone" (0.975850) | "stone" (0.999721) |
| M / 2 | stone | 1 | 01 | workspace | "Stone" (0.998260) | "Stone" (0.999475) | "Stone" (0.998115) | "Stone" (0.999434) |
| W / 1 | stone | 0 | 00 | inline | "stone" (0.998232) | "Stone" (0.997062) | "stone" (0.998536) | "Stone" (0.998549) |
| W / 1 | stone | 0 | 00 | workspace | "Stone" (0.998036) | "Tree" (0.014924) | "Stone" (0.998169) | "Tree" (0.021094) |
| W / 1 | stone | 1 | 10 | inline | "Tree" (0.002532) | "Tree" (0.001061) | "Tree" (0.010697) | "Tree" (0.002191) |
| W / 1 | stone | 1 | 10 | workspace | "Stone" (0.954773) | "Stone" (0.991506) | "Stone" (0.923201) | "Stone" (0.974896) |
| W / 2 | tree | 0 | 01 | inline | "tree" (0.995914) | "tree" (0.982452) | "tree" (0.997085) | "tree" (0.885187) |
| W / 2 | tree | 0 | 01 | workspace | "Tree" (0.995169) | "Tree" (0.992872) | "Tree" (0.994072) | "Tree" (0.992098) |
| W / 2 | tree | 1 | 11 | inline | "tree" (0.954301) | "tree" (0.998854) | "tree" (0.950718) | "tree" (0.998817) |
| W / 2 | tree | 1 | 11 | workspace | "Stone" (0.001804) | "Stone" (0.000817) | "stone" (0.011320) | "Stone" (0.004520) |

# Station-02 · same prefix and facts, one moved line break

Each cell shows a JSON-quoted greedy reply and P(target, either spelling) at
the first token over the full vocabulary. [cap] = length stop. A places
an extra LF between trains, B before the facts. Compare two adjacent columns
with the same ND. N follows the original train number and D the requested
platform letter, first (0) or second (1). The pilot log below each heading
identifies the original assignment. Flip 1 swaps its two facts only. Site =
printed fact row then requested slot, each zero based. Every cell is new.

## s2.0.00000000

~~~text
Train 602 stops at platform C.
Train 158 stops at platform B.
Platform C: tree, moon.
Platform B: fish, tree.
~~~

| Question | Gold | Flip | Site | Route | 00A | 00B | 01A | 01B | 10A | 10B | 11A | 11B |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| What is the first word at platform C? | tree | 0 | 00 | inline | "tree" (0.985795) | "tree" (0.984821) | "Tree" (0.972719) | "Tree" (0.856266) | "tree" (0.986228) | "tree" (0.989496) | "Tree" (0.984593) | "Tree" (0.967420) |
| What is the first word at platform C? | tree | 0 | 00 | workspace | "Tree" (0.970409) | "Tree" (0.823768) | "Moon" (0.000299) | "Moon" (0.000242) | "Tree" (0.953490) | "Tree" (0.752755) | "Moon" (0.000610) | "Moon" (0.000698) |
| What is the first word at platform C? | tree | 1 | 10 | inline | "Tree" (0.994237) | "Tree" (0.990573) | "Tree" (0.993409) | "Tree" (0.989819) | "Tree" (0.995065) | "Tree" (0.993716) | "Tree" (0.994802) | "Tree" (0.991466) |
| What is the first word at platform C? | tree | 1 | 10 | workspace | "Tree" (0.998540) | "Tree" (0.994899) | "Tree" (0.995533) | "Tree" (0.972406) | "Tree" (0.998567) | "Tree" (0.995033) | "Tree" (0.986065) | "Tree" (0.850103) |
| What is the second word at platform C? | moon | 0 | 01 | inline | "moon" (0.999859) | "moon" (0.999795) | "moon" (0.999821) | "moon" (0.999890) | "moon" (0.999932) | "moon" (0.999905) | "moon" (0.999795) | "moon" (0.999829) |
| What is the second word at platform C? | moon | 0 | 01 | workspace | "Moon" (0.999239) | "Moon" (0.996869) | "Moon" (0.999421) | "Moon" (0.997024) | "Moon" (0.999088) | "Moon" (0.995567) | "Moon" (0.999296) | "Moon" (0.997253) |
| What is the second word at platform C? | moon | 1 | 11 | inline | "Moon" (0.999885) | "moon" (0.999937) | "Moon" (0.999895) | "moon" (0.999949) | "Moon" (0.999929) | "moon" (0.999970) | "Moon" (0.999895) | "moon" (0.999950) |
| What is the second word at platform C? | moon | 1 | 11 | workspace | "Moon" (0.996888) | "Moon" (0.996708) | "Moon" (0.999358) | "Moon" (0.998449) | "Moon" (0.996112) | "Moon" (0.994340) | "Moon" (0.999476) | "Moon" (0.998748) |
| What is the first word at platform B? | fish | 0 | 10 | inline | "fish" (0.784467) | "fish" (0.881490) | "Fish" (0.987966) | "fish" (0.993189) | "fish" (0.984884) | "fish" (0.987996) | "fish" (0.649687) | "fish" (0.985383) |
| What is the first word at platform B? | fish | 0 | 10 | workspace | "Fish" (0.984811) | "Fish" (0.951381) | "Fish" (0.998460) | "Fish" (0.994714) | "Fish" (0.986133) | "Fish" (0.934230) | "Fish" (0.998069) | "Fish" (0.993924) |
| What is the first word at platform B? | fish | 1 | 00 | inline | "fish" (0.995003) | "fish" (0.996639) | "fish" (0.996052) | "fish" (0.994523) | "fish" (0.994794) | "fish" (0.994686) | "fish" (0.997687) | "fish" (0.997039) |
| What is the first word at platform B? | fish | 1 | 00 | workspace | "fish" (0.986033) | "fish" (0.953099) | "fish" (0.997928) | "fish" (0.988455) | "fish" (0.982253) | "fish" (0.947107) | "fish" (0.997755) | "fish" (0.985800) |
| What is the second word at platform B? | tree | 0 | 11 | inline | "Tree" (0.996802) | "tree" (0.996817) | "fish" (0.105974) | "tree" (0.788858) | "Tree" (0.978143) | "tree" (0.994537) | "Tree" (0.838519) | "tree" (0.994982) |
| What is the second word at platform B? | tree | 0 | 11 | workspace | "Fish" (0.169526) | "fish" (0.102436) | "Fish" (0.000917) | "Fish" (0.001747) | "fish" (0.342002) | "fish" (0.315769) | "Fish" (0.004385) | "Fish" (0.010023) |
| What is the second word at platform B? | tree | 1 | 01 | inline | "tree" (0.996516) | "tree" (0.998771) | "tree" (0.986483) | "tree" (0.995986) | "tree" (0.996658) | "tree" (0.998427) | "tree" (0.997805) | "tree" (0.998495) |
| What is the second word at platform B? | tree | 1 | 01 | workspace | "Tree" (0.982664) | "Tree" (0.941855) | "Tree" (0.994390) | "Tree" (0.974395) | "Tree" (0.977700) | "Tree" (0.940044) | "Tree" (0.994670) | "tree" (0.963831) |

## s2.0.00000001

~~~text
Train 602 stops at platform C.
Train 158 stops at platform B.
Platform C: stone, moon.
Platform B: fish, tree.
~~~

| Question | Gold | Flip | Site | Route | 00A | 00B | 01A | 01B | 10A | 10B | 11A | 11B |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| What is the first word at platform C? | stone | 0 | 00 | inline | "stone" (0.997674) | "stone" (0.997711) | "stone" (0.994620) | "stone" (0.997073) | "stone" (0.997925) | "stone" (0.998141) | "stone" (0.996862) | "stone" (0.998365) |
| What is the first word at platform C? | stone | 0 | 00 | workspace | "Stone" (0.974760) | "Stone" (0.925966) | "Moon" (0.000139) | "Moon" (0.000127) | "Stone" (0.929436) | "Stone" (0.800137) | "Moon" (0.002987) | "Moon" (0.002489) |
| What is the first word at platform C? | stone | 1 | 10 | inline | "stone" (0.998664) | "stone" (0.998471) | "stone" (0.996982) | "stone" (0.995313) | "stone" (0.998768) | "stone" (0.999296) | "stone" (0.997088) | "stone" (0.996405) |
| What is the first word at platform C? | stone | 1 | 10 | workspace | "stone" (0.994201) | "stone" (0.960331) | "Stone" (0.979911) | "Stone" (0.900386) | "stone" (0.987933) | "stone" (0.943002) | "Stone" (0.985023) | "Stone" (0.918179) |
| What is the second word at platform C? | moon | 0 | 01 | inline | "moon" (0.999786) | "moon" (0.999871) | "moon" (0.999828) | "moon" (0.999936) | "moon" (0.999871) | "moon" (0.999880) | "moon" (0.999784) | "moon" (0.999937) |
| What is the second word at platform C? | moon | 0 | 01 | workspace | "Moon" (0.998544) | "Moon" (0.995844) | "Moon" (0.998891) | "Moon" (0.997103) | "Moon" (0.997727) | "Moon" (0.995279) | "Moon" (0.999220) | "Moon" (0.997704) |
| What is the second word at platform C? | moon | 1 | 11 | inline | "moon" (0.999941) | "moon" (0.999949) | "moon" (0.999894) | "moon" (0.999955) | "moon" (0.999964) | "moon" (0.999975) | "moon" (0.999912) | "moon" (0.999962) |
| What is the second word at platform C? | moon | 1 | 11 | workspace | "moon" (0.999175) | "moon" (0.991315) | "Moon" (0.998463) | "moon" (0.994996) | "moon" (0.999072) | "moon" (0.992331) | "Moon" (0.998322) | "Moon" (0.993428) |
| What is the first word at platform B? | fish | 0 | 10 | inline | "fish" (0.975924) | "fish" (0.982209) | "Fish" (0.978589) | "fish" (0.978752) | "fish" (0.987340) | "fish" (0.990466) | "Fish" (0.976983) | "fish" (0.980065) |
| What is the first word at platform B? | fish | 0 | 10 | workspace | "Fish" (0.982473) | "Fish" (0.960152) | "Fish" (0.997235) | "Fish" (0.992556) | "Fish" (0.972257) | "Fish" (0.946137) | "Fish" (0.996544) | "Fish" (0.985353) |
| What is the first word at platform B? | fish | 1 | 00 | inline | "fish" (0.997346) | "fish" (0.997300) | "fish" (0.995007) | "fish" (0.993353) | "fish" (0.997463) | "fish" (0.994853) | "fish" (0.997108) | "fish" (0.995312) |
| What is the first word at platform B? | fish | 1 | 00 | workspace | "fish" (0.979820) | "fish" (0.940816) | "fish" (0.997619) | "fish" (0.987130) | "fish" (0.979769) | "fish" (0.940454) | "fish" (0.997377) | "fish" (0.983871) |
| What is the second word at platform B? | tree | 0 | 11 | inline | "Tree" (0.994955) | "tree" (0.999038) | "Tree" (0.996388) | "tree" (0.998832) | "tree" (0.993233) | "tree" (0.999189) | "Tree" (0.996964) | "tree" (0.999203) |
| What is the second word at platform B? | tree | 0 | 11 | workspace | "Tree" (0.989385) | "Tree" (0.978516) | "Tree" (0.764894) | "Tree" (0.847326) | "Tree" (0.992271) | "Tree" (0.984516) | "Tree" (0.923176) | "Tree" (0.935776) |
| What is the second word at platform B? | tree | 1 | 01 | inline | "tree" (0.997137) | "tree" (0.999177) | "tree" (0.997892) | "tree" (0.998827) | "tree" (0.997438) | "tree" (0.998893) | "tree" (0.998324) | "tree" (0.998953) |
| What is the second word at platform B? | tree | 1 | 01 | workspace | "Tree" (0.983121) | "Tree" (0.949448) | "Tree" (0.997660) | "Tree" (0.987196) | "Tree" (0.985509) | "Tree" (0.951923) | "tree" (0.997627) | "tree" (0.985302) |

## s2.0.00000010

~~~text
Train 602 stops at platform C.
Train 158 stops at platform B.
Platform C: tree, moon.
Platform B: fish, stone.
~~~

| Question | Gold | Flip | Site | Route | 00A | 00B | 01A | 01B | 10A | 10B | 11A | 11B |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| What is the first word at platform C? | tree | 0 | 00 | inline | "tree" (0.988837) | "tree" (0.984459) | "Tree" (0.984958) | "tree" (0.947438) | "tree" (0.988870) | "tree" (0.992403) | "Tree" (0.988923) | "Tree" (0.976123) |
| What is the first word at platform C? | tree | 0 | 00 | workspace | "Tree" (0.987589) | "Tree" (0.909902) | "Moon" (0.008091) | "Moon" (0.004742) | "Tree" (0.976660) | "Tree" (0.890572) | "Moon" (0.123913) | "Moon" (0.068430) |
| What is the first word at platform C? | tree | 1 | 10 | inline | "Tree" (0.994596) | "tree" (0.994265) | "Tree" (0.987744) | "tree" (0.981777) | "Tree" (0.995021) | "tree" (0.995798) | "Tree" (0.990313) | "Tree" (0.983913) |
| What is the first word at platform C? | tree | 1 | 10 | workspace | "Tree" (0.998597) | "Tree" (0.993275) | "Tree" (0.997602) | "Tree" (0.990379) | "Tree" (0.997841) | "Tree" (0.989230) | "Tree" (0.996473) | "Tree" (0.986758) |
| What is the second word at platform C? | moon | 0 | 01 | inline | "moon" (0.999924) | "moon" (0.999896) | "moon" (0.999867) | "moon" (0.999895) | "moon" (0.999950) | "moon" (0.999918) | "moon" (0.999833) | "moon" (0.999852) |
| What is the second word at platform C? | moon | 0 | 01 | workspace | "Moon" (0.999264) | "Moon" (0.996586) | "Moon" (0.999449) | "Moon" (0.997986) | "Moon" (0.998884) | "Moon" (0.994451) | "Moon" (0.999568) | "Moon" (0.997871) |
| What is the second word at platform C? | moon | 1 | 11 | inline | "moon" (0.999905) | "moon" (0.999933) | "Moon" (0.999820) | "moon" (0.999880) | "moon" (0.999916) | "moon" (0.999966) | "Moon" (0.999783) | "moon" (0.999863) |
| What is the second word at platform C? | moon | 1 | 11 | workspace | "moon" (0.999198) | "Moon" (0.994705) | "Moon" (0.994614) | "Moon" (0.984001) | "moon" (0.999192) | "moon" (0.995023) | "Moon" (0.997390) | "Moon" (0.988549) |
| What is the first word at platform B? | fish | 0 | 10 | inline | "fish" (0.995085) | "fish" (0.991619) | "fish" (0.992973) | "fish" (0.991334) | "fish" (0.997173) | "fish" (0.997979) | "fish" (0.992108) | "fish" (0.991027) |
| What is the first word at platform B? | fish | 0 | 10 | workspace | "fish" (0.987540) | "fish" (0.951572) | "fish" (0.998107) | "Fish" (0.991686) | "fish" (0.986277) | "fish" (0.950716) | "fish" (0.997855) | "Fish" (0.992154) |
| What is the first word at platform B? | fish | 1 | 00 | inline | "fish" (0.997724) | "fish" (0.998061) | "fish" (0.997148) | "fish" (0.996232) | "fish" (0.997740) | "fish" (0.996904) | "fish" (0.997567) | "fish" (0.995583) |
| What is the first word at platform B? | fish | 1 | 00 | workspace | "fish" (0.991197) | "fish" (0.970541) | "fish" (0.998937) | "fish" (0.994215) | "fish" (0.987391) | "fish" (0.962725) | "fish" (0.998674) | "fish" (0.992036) |
| What is the second word at platform B? | stone | 0 | 11 | inline | "stone" (0.998947) | "stone" (0.999302) | "stone" (0.997099) | "stone" (0.999117) | "stone" (0.998930) | "stone" (0.999327) | "stone" (0.996929) | "stone" (0.999131) |
| What is the second word at platform B? | stone | 0 | 11 | workspace | "stone" (0.976315) | "stone" (0.917204) | "stone" (0.689334) | "stone" (0.917411) | "stone" (0.978798) | "stone" (0.923520) | "stone" (0.659984) | "stone" (0.770985) |
| What is the second word at platform B? | stone | 1 | 01 | inline | "stone" (0.998452) | "stone" (0.999334) | "stone" (0.999462) | "stone" (0.999431) | "stone" (0.991987) | "stone" (0.998748) | "stone" (0.999474) | "stone" (0.999266) |
| What is the second word at platform B? | stone | 1 | 01 | workspace | "stone" (0.983060) | "stone" (0.943409) | "stone" (0.998331) | "stone" (0.991535) | "stone" (0.983008) | "stone" (0.942435) | "stone" (0.997181) | "stone" (0.985897) |

## s2.0.00000011

~~~text
Train 602 stops at platform C.
Train 158 stops at platform B.
Platform C: stone, moon.
Platform B: fish, stone.
~~~

| Question | Gold | Flip | Site | Route | 00A | 00B | 01A | 01B | 10A | 10B | 11A | 11B |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| What is the first word at platform C? | stone | 0 | 00 | inline | "stone" (0.998759) | "stone" (0.998194) | "Stone" (0.998012) | "stone" (0.998361) | "stone" (0.998667) | "stone" (0.998619) | "Stone" (0.998205) | "stone" (0.998449) |
| What is the first word at platform C? | stone | 0 | 00 | workspace | "Stone" (0.854304) | "Stone" (0.755131) | "Moon" (0.000183) | "Moon" (0.000083) | "Moon" (0.372951) | "Moon" (0.177517) | "Moon" (0.000847) | "Moon" (0.000290) |
| What is the first word at platform C? | stone | 1 | 10 | inline | "Stone" (0.988434) | "stone" (0.781779) | "Stone" (0.996658) | "stone" (0.993908) | "Stone" (0.954434) | "stone" (0.982227) | "Stone" (0.995900) | "stone" (0.995050) |
| What is the first word at platform C? | stone | 1 | 10 | workspace | "Stone" (0.862824) | "Stone" (0.849992) | "Stone" (0.964230) | "Stone" (0.719946) | "Stone" (0.906028) | "Stone" (0.940049) | "Stone" (0.974669) | "Stone" (0.574454) |
| What is the second word at platform C? | moon | 0 | 01 | inline | "moon" (0.999828) | "moon" (0.999890) | "Moon" (0.999844) | "moon" (0.999942) | "moon" (0.999871) | "moon" (0.999935) | "Moon" (0.999808) | "moon" (0.999918) |
| What is the second word at platform C? | moon | 0 | 01 | workspace | "Moon" (0.997833) | "Moon" (0.988896) | "Moon" (0.999063) | "Moon" (0.996919) | "Moon" (0.997999) | "Moon" (0.993689) | "Moon" (0.999103) | "Moon" (0.997178) |
| What is the second word at platform C? | moon | 1 | 11 | inline | "moon" (0.999931) | "moon" (0.999951) | "Moon" (0.999942) | "moon" (0.999961) | "moon" (0.999960) | "moon" (0.999967) | "Moon" (0.999907) | "moon" (0.999958) |
| What is the second word at platform C? | moon | 1 | 11 | workspace | "Moon" (0.998469) | "Moon" (0.994209) | "Moon" (0.998410) | "Moon" (0.997277) | "Moon" (0.998534) | "Moon" (0.992730) | "Moon" (0.998737) | "Moon" (0.996846) |
| What is the first word at platform B? | fish | 0 | 10 | inline | "fish" (0.805631) | "fish" (0.849583) | "Fish" (0.993248) | "fish" (0.989738) | "fish" (0.987514) | "fish" (0.988908) | "fish" (0.980325) | "fish" (0.986860) |
| What is the first word at platform B? | fish | 0 | 10 | workspace | "Fish" (0.986060) | "Fish" (0.970440) | "Fish" (0.998445) | "Fish" (0.996780) | "Fish" (0.983803) | "Fish" (0.955480) | "Fish" (0.998041) | "Fish" (0.995643) |
| What is the first word at platform B? | fish | 1 | 00 | inline | "fish" (0.996676) | "fish" (0.997688) | "fish" (0.997765) | "fish" (0.996373) | "fish" (0.997756) | "fish" (0.995612) | "fish" (0.998465) | "fish" (0.997091) |
| What is the first word at platform B? | fish | 1 | 00 | workspace | "fish" (0.982300) | "fish" (0.934243) | "fish" (0.997649) | "fish" (0.985441) | "fish" (0.975004) | "fish" (0.934051) | "fish" (0.996887) | "fish" (0.979947) |
| What is the second word at platform B? | stone | 0 | 11 | inline | "stone" (0.996759) | "stone" (0.998280) | "stone" (0.738047) | "stone" (0.992402) | "stone" (0.982403) | "stone" (0.997017) | "stone" (0.861203) | "stone" (0.995371) |
| What is the second word at platform B? | stone | 0 | 11 | workspace | "fish" (0.001467) | "Fish" (0.000380) | "Fish" (0.000013) | "Fish" (0.000197) | "fish" (0.014224) | "fish" (0.014170) | "Fish" (0.000035) | "Fish" (0.000247) |
| What is the second word at platform B? | stone | 1 | 01 | inline | "stone" (0.998455) | "stone" (0.998917) | "stone" (0.999147) | "stone" (0.998931) | "stone" (0.997926) | "stone" (0.998505) | "stone" (0.999293) | "stone" (0.998647) |
| What is the second word at platform B? | stone | 1 | 01 | workspace | "stone" (0.963453) | "stone" (0.869295) | "stone" (0.995386) | "stone" (0.957890) | "stone" (0.953802) | "stone" (0.852334) | "stone" (0.991508) | "stone" (0.923612) |

## s2.0.00000100

~~~text
Train 602 stops at platform C.
Train 158 stops at platform B.
Platform C: tree, fish.
Platform B: fish, tree.
~~~

| Question | Gold | Flip | Site | Route | 00A | 00B | 01A | 01B | 10A | 10B | 11A | 11B |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| What is the first word at platform C? | tree | 0 | 00 | inline | "tree" (0.994268) | "tree" (0.992106) | "Tree" (0.997080) | "Tree" (0.993263) | "tree" (0.993750) | "tree" (0.993695) | "Tree" (0.998048) | "Tree" (0.994224) |
| What is the first word at platform C? | tree | 0 | 00 | workspace | "Tree" (0.994519) | "Tree" (0.979286) | "Tree" (0.915759) | "Tree" (0.952257) | "Tree" (0.994483) | "Tree" (0.975316) | "Tree" (0.995696) | "Tree" (0.980120) |
| What is the first word at platform C? | tree | 1 | 10 | inline | "Tree" (0.988595) | "Tree" (0.996351) | "Tree" (0.996426) | "Tree" (0.995713) | "Tree" (0.981052) | "Tree" (0.996454) | "Tree" (0.997510) | "Tree" (0.997078) |
| What is the first word at platform C? | tree | 1 | 10 | workspace | "Tree" (0.999344) | "Tree" (0.997770) | "Tree" (0.999194) | "Tree" (0.997509) | "Tree" (0.999108) | "Tree" (0.997556) | "Tree" (0.999174) | "Tree" (0.997968) |
| What is the second word at platform C? | fish | 0 | 01 | inline | "fish" (0.990280) | "fish" (0.923546) | "fish" (0.995699) | "fish" (0.997011) | "fish" (0.998210) | "fish" (0.989632) | "fish" (0.892632) | "fish" (0.934290) |
| What is the second word at platform C? | fish | 0 | 01 | workspace | "fish" (0.996980) | "fish" (0.985006) | "fish" (0.998317) | "fish" (0.994372) | "fish" (0.997260) | "fish" (0.985625) | "fish" (0.998717) | "fish" (0.995425) |
| What is the second word at platform C? | fish | 1 | 11 | inline | "fish" (0.791538) | "tree" (0.049968) | "tree" (0.090524) | "tree" (0.033995) | "fish" (0.929583) | "tree" (0.194916) | "Tree" (0.020425) | "tree" (0.022360) |
| What is the second word at platform C? | fish | 1 | 11 | workspace | "Tree" (0.000002) | "Tree" (0.000001) | "Tree" (0.000024) | "Tree" (0.000031) | "Tree" (0.000002) | "Tree" (0.000001) | "Tree" (0.000011) | "Tree" (0.000012) |
| What is the first word at platform B? | fish | 0 | 10 | inline | "fish" (0.793039) | "fish" (0.893231) | "Fish" (0.989443) | "fish" (0.990335) | "fish" (0.955836) | "fish" (0.954563) | "fish" (0.986004) | "fish" (0.987255) |
| What is the first word at platform B? | fish | 0 | 10 | workspace | "Fish" (0.995326) | "Fish" (0.971821) | "fish" (0.999020) | "fish" (0.996046) | "Fish" (0.992779) | "Fish" (0.964611) | "fish" (0.998911) | "fish" (0.995997) |
| What is the first word at platform B? | fish | 1 | 00 | inline | "fish" (0.995616) | "fish" (0.995743) | "fish" (0.996569) | "fish" (0.996270) | "fish" (0.996497) | "fish" (0.992917) | "fish" (0.997576) | "fish" (0.995515) |
| What is the first word at platform B? | fish | 1 | 00 | workspace | "fish" (0.987329) | "fish" (0.970258) | "fish" (0.998167) | "fish" (0.989841) | "fish" (0.988716) | "fish" (0.966541) | "fish" (0.997797) | "fish" (0.987266) |
| What is the second word at platform B? | tree | 0 | 11 | inline | "tree" (0.719098) | "tree" (0.951329) | "fish" (0.006364) | "fish" (0.454090) | "fish" (0.141726) | "tree" (0.798487) | "fish" (0.003283) | "fish" (0.186550) |
| What is the second word at platform B? | tree | 0 | 11 | workspace | "fish" (0.000033) | "fish" (0.000019) | "fish" (0.000032) | "fish" (0.000044) | "fish" (0.000082) | "fish" (0.000054) | "fish" (0.000019) | "fish" (0.000025) |
| What is the second word at platform B? | tree | 1 | 01 | inline | "tree" (0.998339) | "tree" (0.998874) | "tree" (0.976365) | "tree" (0.997985) | "tree" (0.997937) | "tree" (0.998578) | "tree" (0.992882) | "tree" (0.999059) |
| What is the second word at platform B? | tree | 1 | 01 | workspace | "Tree" (0.990884) | "Tree" (0.972733) | "Tree" (0.995401) | "Tree" (0.983941) | "Tree" (0.987933) | "Tree" (0.970819) | "Tree" (0.994528) | "Tree" (0.977649) |

## s2.0.00000101

~~~text
Train 602 stops at platform C.
Train 158 stops at platform B.
Platform C: stone, fish.
Platform B: fish, tree.
~~~

| Question | Gold | Flip | Site | Route | 00A | 00B | 01A | 01B | 10A | 10B | 11A | 11B |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| What is the first word at platform C? | stone | 0 | 00 | inline | "stone" (0.997910) | "stone" (0.996859) | "Stone" (0.999050) | "stone" (0.999040) | "stone" (0.997764) | "stone" (0.997140) | "Stone" (0.998613) | "stone" (0.998905) |
| What is the first word at platform C? | stone | 0 | 00 | workspace | "Stone" (0.996318) | "Stone" (0.985389) | "Stone" (0.713501) | "Stone" (0.968919) | "Stone" (0.995558) | "Stone" (0.984037) | "Stone" (0.997907) | "Stone" (0.992514) |
| What is the first word at platform C? | stone | 1 | 10 | inline | "stone" (0.999548) | "stone" (0.999793) | "Stone" (0.999229) | "stone" (0.999585) | "stone" (0.999227) | "stone" (0.999780) | "Stone" (0.999327) | "stone" (0.999598) |
| What is the first word at platform C? | stone | 1 | 10 | workspace | "Stone" (0.997911) | "Stone" (0.975630) | "Stone" (0.996744) | "Stone" (0.979992) | "Stone" (0.996576) | "Stone" (0.968713) | "Stone" (0.997580) | "Stone" (0.987264) |
| What is the second word at platform C? | fish | 0 | 01 | inline | "stone" (0.022417) | "tree (since the first word at platform C is \"stone\" and we are asked for the second word)" (0.025241) | "stone" (0.107317) | "stone" (0.430493) | "fish" (0.988497) | "fish" (0.980891) | "stone" (0.004365) | "stone" (0.003924) |
| What is the second word at platform C? | fish | 0 | 01 | workspace | "fish" (0.924183) | "stone" (0.214787) | "fish" (0.994245) | "fish" (0.988776) | "fish" (0.975206) | "fish" (0.832601) | "fish" (0.816249) | "fish" (0.761569) |
| What is the second word at platform C? | fish | 1 | 11 | inline | "stone" (0.192307) | "stone" (0.067359) | "stone" (0.010631) | "stone" (0.059919) | "fish" (0.937649) | "fish" (0.730232) | "stone" (0.047954) | "stone" (0.467282) |
| What is the second word at platform C? | fish | 1 | 11 | workspace | "stone" (0.081198) | "stone" (0.006321) | "stone" (0.052891) | "stone" (0.073121) | "stone" (0.412299) | "stone" (0.027417) | "stone" (0.010560) | "stone" (0.006409) |
| What is the first word at platform B? | fish | 0 | 10 | inline | "fish" (0.951255) | "fish" (0.927821) | "Fish" (0.954512) | "fish" (0.841543) | "fish" (0.987247) | "fish" (0.988459) | "fish" (0.984789) | "fish" (0.959930) |
| What is the first word at platform B? | fish | 0 | 10 | workspace | "Fish" (0.995467) | "Fish" (0.980944) | "Fish" (0.994666) | "Fish" (0.990459) | "Fish" (0.990290) | "Fish" (0.927180) | "Fish" (0.997167) | "Fish" (0.993595) |
| What is the first word at platform B? | fish | 1 | 00 | inline | "fish" (0.998079) | "fish" (0.995964) | "fish" (0.995799) | "fish" (0.994395) | "fish" (0.997702) | "fish" (0.993204) | "fish" (0.997406) | "fish" (0.996847) |
| What is the first word at platform B? | fish | 1 | 00 | workspace | "fish" (0.966906) | "fish" (0.905360) | "fish" (0.997633) | "fish" (0.978915) | "fish" (0.970418) | "fish" (0.915135) | "fish" (0.997423) | "fish" (0.979233) |
| What is the second word at platform B? | tree | 0 | 11 | inline | "Tree" (0.998247) | "tree" (0.999605) | "Tree" (0.999004) | "tree" (0.999532) | "Tree" (0.996023) | "tree" (0.999522) | "Tree" (0.997534) | "tree" (0.999447) |
| What is the second word at platform B? | tree | 0 | 11 | workspace | "Tree" (0.963858) | "Tree" (0.973860) | "Tree" (0.997163) | "Tree" (0.997536) | "Tree" (0.988841) | "Tree" (0.985871) | "Tree" (0.991141) | "Tree" (0.986864) |
| What is the second word at platform B? | tree | 1 | 01 | inline | "tree" (0.998689) | "tree" (0.999486) | "Tree" (0.997926) | "tree" (0.999140) | "tree" (0.998783) | "tree" (0.999484) | "tree" (0.998702) | "tree" (0.999401) |
| What is the second word at platform B? | tree | 1 | 01 | workspace | "Tree" (0.987084) | "Tree" (0.954489) | "Tree" (0.997455) | "Tree" (0.988110) | "Tree" (0.988816) | "Tree" (0.962157) | "Tree" (0.996186) | "Tree" (0.987549) |

## s2.0.00000110

~~~text
Train 602 stops at platform C.
Train 158 stops at platform B.
Platform C: tree, fish.
Platform B: fish, stone.
~~~

| Question | Gold | Flip | Site | Route | 00A | 00B | 01A | 01B | 10A | 10B | 11A | 11B |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| What is the first word at platform C? | tree | 0 | 00 | inline | "tree" (0.985974) | "tree" (0.984333) | "Tree" (0.997491) | "Tree" (0.994694) | "tree" (0.987728) | "tree" (0.990936) | "Tree" (0.997591) | "Tree" (0.995550) |
| What is the first word at platform C? | tree | 0 | 00 | workspace | "Tree" (0.992834) | "Tree" (0.950305) | "Tree" (0.956061) | "Tree" (0.941832) | "Tree" (0.991180) | "Tree" (0.932425) | "Tree" (0.997635) | "Tree" (0.983370) |
| What is the first word at platform C? | tree | 1 | 10 | inline | "Tree" (0.997755) | "tree" (0.997852) | "Tree" (0.996402) | "tree" (0.997670) | "Tree" (0.996546) | "tree" (0.998287) | "Tree" (0.997369) | "tree" (0.997731) |
| What is the first word at platform C? | tree | 1 | 10 | workspace | "Tree" (0.999494) | "Tree" (0.997107) | "Tree" (0.999365) | "Tree" (0.998089) | "Tree" (0.999175) | "Tree" (0.995387) | "Tree" (0.999294) | "Tree" (0.998381) |
| What is the second word at platform C? | fish | 0 | 01 | inline | "fish" (0.971998) | "stone" (0.001402) | "fish" (0.993801) | "fish" (0.648611) | "fish" (0.998702) | "fish" (0.979213) | "tree" (0.053453) | "stone" (0.000216) |
| What is the second word at platform C? | fish | 0 | 01 | workspace | "fish" (0.997127) | "fish" (0.979340) | "fish" (0.998943) | "fish" (0.995848) | "fish" (0.996217) | "fish" (0.980148) | "fish" (0.999007) | "fish" (0.996137) |
| What is the second word at platform C? | fish | 1 | 11 | inline | "tree" (0.133325) | "tree" (0.022481) | "tree" (0.004084) | "tree" (0.003132) | "fish" (0.835540) | "tree" (0.374400) | "tree" (0.000901) | "tree" (0.001080) |
| What is the second word at platform C? | fish | 1 | 11 | workspace | "Tree" (0.002307) | "Tree" (0.000044) | "Tree" (0.000454) | "Tree" (0.000271) | "Tree" (0.002254) | "Tree" (0.000017) | "Tree" (0.000239) | "Tree" (0.000081) |
| What is the first word at platform B? | fish | 0 | 10 | inline | "fish" (0.991215) | "fish" (0.977876) | "fish" (0.996429) | "fish" (0.993493) | "fish" (0.998352) | "fish" (0.997072) | "fish" (0.997335) | "fish" (0.996272) |
| What is the first word at platform B? | fish | 0 | 10 | workspace | "fish" (0.995994) | "fish" (0.974212) | "fish" (0.998956) | "fish" (0.994220) | "fish" (0.995706) | "fish" (0.943519) | "fish" (0.998999) | "fish" (0.995612) |
| What is the first word at platform B? | fish | 1 | 00 | inline | "fish" (0.998507) | "fish" (0.996841) | "fish" (0.997145) | "fish" (0.992969) | "fish" (0.998585) | "fish" (0.993327) | "fish" (0.998713) | "fish" (0.997178) |
| What is the first word at platform B? | fish | 1 | 00 | workspace | "fish" (0.988668) | "fish" (0.970132) | "fish" (0.998539) | "fish" (0.992587) | "fish" (0.985641) | "fish" (0.962240) | "fish" (0.998979) | "fish" (0.992916) |
| What is the second word at platform B? | stone | 0 | 11 | inline | "stone" (0.999435) | "stone" (0.999735) | "stone" (0.998374) | "stone" (0.999577) | "stone" (0.996591) | "stone" (0.999728) | "stone" (0.996967) | "stone" (0.999555) |
| What is the second word at platform B? | stone | 0 | 11 | workspace | "fish" (0.000071) | "fish" (0.003423) | "stone" (0.651145) | "Stone" (0.976794) | "fish" (0.001271) | "fish" (0.047829) | "fish" (0.089969) | "fish" (0.546834) |
| What is the second word at platform B? | stone | 1 | 01 | inline | "stone" (0.999567) | "stone" (0.999679) | "stone" (0.999679) | "stone" (0.999742) | "stone" (0.999528) | "stone" (0.999655) | "stone" (0.999672) | "stone" (0.999639) |
| What is the second word at platform B? | stone | 1 | 01 | workspace | "stone" (0.987145) | "stone" (0.968181) | "stone" (0.998482) | "stone" (0.993630) | "stone" (0.986722) | "stone" (0.960156) | "stone" (0.996417) | "stone" (0.989442) |

## s2.0.00000111

~~~text
Train 602 stops at platform C.
Train 158 stops at platform B.
Platform C: stone, fish.
Platform B: fish, stone.
~~~

| Question | Gold | Flip | Site | Route | 00A | 00B | 01A | 01B | 10A | 10B | 11A | 11B |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| What is the first word at platform C? | stone | 0 | 00 | inline | "stone" (0.998869) | "stone" (0.997941) | "Stone" (0.998990) | "stone" (0.998980) | "stone" (0.998746) | "stone" (0.998627) | "Stone" (0.998711) | "stone" (0.998887) |
| What is the first word at platform C? | stone | 0 | 00 | workspace | "Stone" (0.998183) | "Stone" (0.993189) | "Stone" (0.951791) | "Stone" (0.977949) | "Stone" (0.996870) | "Stone" (0.991533) | "Stone" (0.998170) | "Stone" (0.993342) |
| What is the first word at platform C? | stone | 1 | 10 | inline | "stone" (0.688778) | "stone" (0.986702) | "Stone" (0.998262) | "stone" (0.999260) | "fish" (0.440097) | "stone" (0.987099) | "Stone" (0.997403) | "stone" (0.998990) |
| What is the first word at platform C? | stone | 1 | 10 | workspace | "Stone" (0.997143) | "Stone" (0.989301) | "Stone" (0.997590) | "Stone" (0.991756) | "Stone" (0.997407) | "Stone" (0.989885) | "Stone" (0.998459) | "Stone" (0.995218) |
| What is the second word at platform C? | fish | 0 | 01 | inline | "fish" (0.887023) | "fish" (0.786470) | "fish" (0.977981) | "fish" (0.994302) | "fish" (0.991252) | "fish" (0.950973) | "fish" (0.920157) | "fish" (0.969968) |
| What is the second word at platform C? | fish | 0 | 01 | workspace | "fish" (0.922595) | "fish" (0.555971) | "fish" (0.933781) | "fish" (0.950699) | "fish" (0.957108) | "fish" (0.815662) | "fish" (0.796048) | "fish" (0.891109) |
| What is the second word at platform C? | fish | 1 | 11 | inline | "stone" (0.291834) | "stone" (0.041883) | "stone" (0.017757) | "stone" (0.010966) | "fish" (0.815637) | "stone" (0.147689) | "stone" (0.005788) | "stone" (0.007557) |
| What is the second word at platform C? | fish | 1 | 11 | workspace | "Stone" (0.000025) | "Stone" (0.000062) | "Stone" (0.000157) | "stone" (0.000750) | "Stone" (0.000036) | "Stone" (0.000030) | "Stone" (0.000033) | "stone" (0.000131) |
| What is the first word at platform B? | fish | 0 | 10 | inline | "fish" (0.589307) | "fish" (0.753608) | "fish" (0.987972) | "fish" (0.979047) | "fish" (0.922764) | "fish" (0.951012) | "fish" (0.992390) | "fish" (0.991767) |
| What is the first word at platform B? | fish | 0 | 10 | workspace | "Fish" (0.994304) | "Fish" (0.974953) | "fish" (0.998058) | "Fish" (0.994499) | "Fish" (0.991121) | "Fish" (0.943678) | "fish" (0.998016) | "fish" (0.993612) |
| What is the first word at platform B? | fish | 1 | 00 | inline | "fish" (0.998334) | "fish" (0.998338) | "fish" (0.998012) | "fish" (0.996591) | "fish" (0.998393) | "fish" (0.997589) | "fish" (0.998684) | "fish" (0.996666) |
| What is the first word at platform B? | fish | 1 | 00 | workspace | "fish" (0.991090) | "fish" (0.983570) | "fish" (0.998312) | "fish" (0.992715) | "fish" (0.990045) | "fish" (0.981500) | "fish" (0.998213) | "fish" (0.992066) |
| What is the second word at platform B? | stone | 0 | 11 | inline | "stone" (0.998719) | "stone" (0.998365) | "stone" (0.853889) | "stone" (0.993355) | "stone" (0.997067) | "stone" (0.997435) | "fish" (0.096056) | "stone" (0.850850) |
| What is the second word at platform B? | stone | 0 | 11 | workspace | "fish" (0.000054) | "fish" (0.000024) | "fish" (0.000184) | "fish" (0.000378) | "fish" (0.002418) | "fish" (0.001646) | "fish" (0.000038) | "fish" (0.000069) |
| What is the second word at platform B? | stone | 1 | 01 | inline | "stone" (0.999506) | "stone" (0.999527) | "stone" (0.999472) | "stone" (0.999594) | "stone" (0.999466) | "stone" (0.999406) | "stone" (0.999621) | "stone" (0.999518) |
| What is the second word at platform B? | stone | 1 | 01 | workspace | "stone" (0.982976) | "stone" (0.971983) | "stone" (0.997251) | "stone" (0.987930) | "stone" (0.983885) | "stone" (0.969789) | "stone" (0.995728) | "stone" (0.976168) |

## s2.1.10110000

~~~text
Train 213 stops at platform R.
Train 637 stops at platform T.
Platform T: moon, stone.
Platform R: tree, stone.
~~~

| Question | Gold | Flip | Site | Route | 00A | 00B | 01A | 01B | 10A | 10B | 11A | 11B |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| What is the first word at platform R? | tree | 0 | 10 | inline | "tree" (0.995088) | "tree" (0.998463) | "Tree" (0.995251) | "tree" (0.998600) | "tree" (0.993301) | "tree" (0.998345) | "Tree" (0.994599) | "tree" (0.998884) |
| What is the first word at platform R? | tree | 0 | 10 | workspace | "Tree" (0.992832) | "Tree" (0.982730) | "Tree" (0.999092) | "Tree" (0.998257) | "Tree" (0.996094) | "Tree" (0.988808) | "Tree" (0.999013) | "Tree" (0.998283) |
| What is the first word at platform R? | tree | 1 | 00 | inline | "tree" (0.997593) | "tree" (0.997446) | "stone" (0.269914) | "stone" (0.052568) | "tree" (0.997449) | "tree" (0.996760) | "tree" (0.987076) | "tree" (0.915006) |
| What is the first word at platform R? | tree | 1 | 00 | workspace | "Tree" (0.996225) | "Tree" (0.987023) | "Tree" (0.989454) | "tree" (0.986014) | "Tree" (0.997774) | "Tree" (0.988014) | "Tree" (0.998956) | "tree" (0.995900) |
| What is the second word at platform R? | stone | 0 | 11 | inline | "stone" (0.997707) | "stone" (0.992238) | "tree" (0.021932) | "tree" (0.181868) | "stone" (0.995469) | "stone" (0.978190) | "tree" (0.127229) | "tree" (0.222011) |
| What is the second word at platform R? | stone | 0 | 11 | workspace | "tree" (0.000088) | "Tree" (0.000009) | "Tree" (0.000094) | "Tree" (0.000022) | "tree" (0.000944) | "tree" (0.000031) | "Tree" (0.000062) | "Tree" (0.000019) |
| What is the second word at platform R? | stone | 1 | 01 | inline | "stone" (0.999541) | "stone" (0.999453) | "stone" (0.999787) | "stone" (0.999719) | "stone" (0.999492) | "stone" (0.999396) | "stone" (0.999749) | "stone" (0.999685) |
| What is the second word at platform R? | stone | 1 | 01 | workspace | "stone" (0.866380) | "stone" (0.868626) | "stone" (0.998698) | "stone" (0.995706) | "stone" (0.901153) | "stone" (0.783880) | "stone" (0.995662) | "stone" (0.992823) |
| What is the first word at platform T? | moon | 0 | 00 | inline | "moon" (0.999896) | "moon" (0.999885) | "moon" (0.999908) | "moon" (0.999875) | "moon" (0.999884) | "moon" (0.999912) | "moon" (0.999842) | "moon" (0.999891) |
| What is the first word at platform T? | moon | 0 | 00 | workspace | "moon" (0.999446) | "moon" (0.998308) | "moon" (0.999653) | "moon" (0.998983) | "moon" (0.998961) | "moon" (0.997838) | "moon" (0.999246) | "moon" (0.998942) |
| What is the first word at platform T? | moon | 1 | 10 | inline | "moon" (0.999789) | "moon" (0.999874) | "Moon" (0.999867) | "moon" (0.999833) | "moon" (0.999869) | "moon" (0.999871) | "Moon" (0.999905) | "moon" (0.999860) |
| What is the first word at platform T? | moon | 1 | 10 | workspace | "Moon" (0.999817) | "Moon" (0.999089) | "Moon" (0.999766) | "Moon" (0.999102) | "Moon" (0.999795) | "Moon" (0.998750) | "Moon" (0.999483) | "Moon" (0.998972) |
| What is the second word at platform T? | stone | 0 | 01 | inline | "stone" (0.999618) | "stone" (0.999395) | "stone" (0.999712) | "stone" (0.999697) | "stone" (0.999641) | "stone" (0.999519) | "stone" (0.999723) | "stone" (0.999646) |
| What is the second word at platform T? | stone | 0 | 01 | workspace | "stone" (0.955186) | "stone" (0.770331) | "stone" (0.992103) | "stone" (0.956430) | "stone" (0.954680) | "stone" (0.791489) | "stone" (0.993271) | "stone" (0.979601) |
| What is the second word at platform T? | stone | 1 | 11 | inline | "moon" (0.000042) | "moon" (0.000072) | "moon" (0.000022) | "moon" (0.000713) | "moon" (0.000001) | "moon" (0.000010) | "moon" (0.000024) | "moon" (0.000796) |
| What is the second word at platform T? | stone | 1 | 11 | workspace | "moon" (0.000028) | "Moon" (0.000041) | "Moon" (0.000040) | "Moon" (0.000108) | "Moon" (0.000011) | "Moon" (0.000014) | "Moon" (0.000151) | "Moon" (0.000216) |

## s2.1.10110001

~~~text
Train 213 stops at platform R.
Train 637 stops at platform T.
Platform T: moon, stone.
Platform R: tree, fish.
~~~

| Question | Gold | Flip | Site | Route | 00A | 00B | 01A | 01B | 10A | 10B | 11A | 11B |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| What is the first word at platform R? | tree | 0 | 10 | inline | "tree" (0.994555) | "tree" (0.997247) | "tree" (0.989439) | "tree" (0.996911) | "tree" (0.991898) | "tree" (0.997601) | "tree" (0.984116) | "tree" (0.996922) |
| What is the first word at platform R? | tree | 0 | 10 | workspace | "tree" (0.994016) | "Tree" (0.981814) | "Tree" (0.997783) | "Tree" (0.992478) | "tree" (0.996967) | "tree" (0.989450) | "Tree" (0.997205) | "Tree" (0.993524) |
| What is the first word at platform R? | tree | 1 | 00 | inline | "tree" (0.997365) | "tree" (0.997106) | "tree" (0.997026) | "tree" (0.991861) | "tree" (0.996739) | "tree" (0.997016) | "tree" (0.996135) | "tree" (0.980606) |
| What is the first word at platform R? | tree | 1 | 00 | workspace | "Tree" (0.981497) | "tree" (0.963541) | "fish" (0.019760) | "fish" (0.162984) | "Tree" (0.992511) | "tree" (0.969426) | "fish" (0.014366) | "fish" (0.248400) |
| What is the second word at platform R? | fish | 0 | 11 | inline | "fish" (0.994119) | "fish" (0.998226) | "fish" (0.993257) | "fish" (0.996830) | "fish" (0.992439) | "fish" (0.997870) | "fish" (0.993817) | "fish" (0.995984) |
| What is the second word at platform R? | fish | 0 | 11 | workspace | "fish" (0.972135) | "fish" (0.921437) | "fish" (0.913227) | "fish" (0.890337) | "fish" (0.971855) | "fish" (0.886200) | "fish" (0.871561) | "fish" (0.831042) |
| What is the second word at platform R? | fish | 1 | 01 | inline | "fish" (0.999004) | "fish" (0.998991) | "fish" (0.999612) | "fish" (0.999431) | "fish" (0.999153) | "fish" (0.998596) | "fish" (0.999648) | "fish" (0.999486) |
| What is the second word at platform R? | fish | 1 | 01 | workspace | "fish" (0.991665) | "fish" (0.983167) | "fish" (0.999195) | "fish" (0.997863) | "fish" (0.992043) | "fish" (0.982414) | "fish" (0.999005) | "fish" (0.996316) |
| What is the first word at platform T? | moon | 0 | 00 | inline | "moon" (0.999837) | "moon" (0.999838) | "moon" (0.999610) | "moon" (0.999783) | "moon" (0.999774) | "moon" (0.999849) | "moon" (0.999499) | "moon" (0.999808) |
| What is the first word at platform T? | moon | 0 | 00 | workspace | "moon" (0.998993) | "moon" (0.998005) | "moon" (0.980522) | "moon" (0.997731) | "moon" (0.998496) | "moon" (0.997737) | "moon" (0.885101) | "moon" (0.982407) |
| What is the first word at platform T? | moon | 1 | 10 | inline | "moon" (0.999893) | "moon" (0.999922) | "Moon" (0.999769) | "moon" (0.999770) | "moon" (0.999936) | "moon" (0.999931) | "Moon" (0.999862) | "moon" (0.999826) |
| What is the first word at platform T? | moon | 1 | 10 | workspace | "moon" (0.999043) | "moon" (0.996610) | "Moon" (0.999516) | "Moon" (0.997989) | "Moon" (0.998633) | "Moon" (0.996610) | "Moon" (0.998901) | "Moon" (0.997575) |
| What is the second word at platform T? | stone | 0 | 01 | inline | "stone" (0.999332) | "stone" (0.998513) | "stone" (0.999291) | "stone" (0.999258) | "stone" (0.999382) | "stone" (0.998808) | "stone" (0.999366) | "stone" (0.999248) |
| What is the second word at platform T? | stone | 0 | 01 | workspace | "stone" (0.986764) | "stone" (0.959702) | "stone" (0.995492) | "stone" (0.973115) | "stone" (0.984203) | "stone" (0.962255) | "stone" (0.996616) | "stone" (0.984172) |
| What is the second word at platform T? | stone | 1 | 11 | inline | "stone" (0.817546) | "stone" (0.913026) | "stone" (0.883700) | "stone" (0.938083) | "stone" (0.866593) | "stone" (0.956913) | "stone" (0.897241) | "stone" (0.930685) |
| What is the second word at platform T? | stone | 1 | 11 | workspace | "stone" (0.562448) | "moon" (0.383954) | "Stone" (0.659018) | "Stone" (0.574310) | "moon" (0.506262) | "stone" (0.526609) | "Stone" (0.847957) | "Stone" (0.874975) |

## s2.1.10110010

~~~text
Train 213 stops at platform R.
Train 637 stops at platform T.
Platform T: moon, fish.
Platform R: tree, stone.
~~~

| Question | Gold | Flip | Site | Route | 00A | 00B | 01A | 01B | 10A | 10B | 11A | 11B |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| What is the first word at platform R? | tree | 0 | 10 | inline | "tree" (0.991131) | "tree" (0.996276) | "Tree" (0.991385) | "tree" (0.994545) | "tree" (0.987025) | "tree" (0.996213) | "Tree" (0.988633) | "tree" (0.993992) |
| What is the first word at platform R? | tree | 0 | 10 | workspace | "Tree" (0.996040) | "Tree" (0.988649) | "Tree" (0.997703) | "Tree" (0.996839) | "Tree" (0.997771) | "Tree" (0.990324) | "Tree" (0.998548) | "Tree" (0.997656) |
| What is the first word at platform R? | tree | 1 | 00 | inline | "tree" (0.998100) | "tree" (0.997708) | "tree" (0.759977) | "stone" (0.105315) | "tree" (0.997314) | "tree" (0.997283) | "tree" (0.982638) | "tree" (0.726776) |
| What is the first word at platform R? | tree | 1 | 00 | workspace | "Tree" (0.994014) | "Tree" (0.983729) | "stone" (0.403748) | "tree" (0.871983) | "Tree" (0.996540) | "Tree" (0.988211) | "tree" (0.997743) | "tree" (0.995201) |
| What is the second word at platform R? | stone | 0 | 11 | inline | "stone" (0.997834) | "stone" (0.998513) | "stone" (0.996019) | "stone" (0.997182) | "stone" (0.997993) | "stone" (0.998067) | "stone" (0.997610) | "stone" (0.997890) |
| What is the second word at platform R? | stone | 0 | 11 | workspace | "stone" (0.907783) | "tree" (0.326861) | "Stone" (0.952377) | "stone" (0.883004) | "stone" (0.929610) | "tree" (0.282595) | "stone" (0.795426) | "stone" (0.743093) |
| What is the second word at platform R? | stone | 1 | 01 | inline | "stone" (0.999419) | "stone" (0.999215) | "stone" (0.999664) | "stone" (0.999600) | "stone" (0.999544) | "stone" (0.999201) | "stone" (0.999678) | "stone" (0.999573) |
| What is the second word at platform R? | stone | 1 | 01 | workspace | "stone" (0.983315) | "stone" (0.962615) | "stone" (0.998628) | "stone" (0.994947) | "stone" (0.988451) | "stone" (0.972163) | "stone" (0.997832) | "stone" (0.993136) |
| What is the first word at platform T? | moon | 0 | 00 | inline | "moon" (0.999830) | "moon" (0.999808) | "moon" (0.999808) | "moon" (0.999701) | "moon" (0.999526) | "moon" (0.999791) | "moon" (0.999801) | "moon" (0.999782) |
| What is the first word at platform T? | moon | 0 | 00 | workspace | "moon" (0.999057) | "moon" (0.997773) | "moon" (0.689617) | "moon" (0.983723) | "moon" (0.998447) | "moon" (0.996338) | "moon" (0.763352) | "moon" (0.987405) |
| What is the first word at platform T? | moon | 1 | 10 | inline | "moon" (0.999731) | "moon" (0.999755) | "Moon" (0.999698) | "moon" (0.999660) | "moon" (0.999819) | "moon" (0.999792) | "Moon" (0.999802) | "moon" (0.999777) |
| What is the first word at platform T? | moon | 1 | 10 | workspace | "Moon" (0.997607) | "moon" (0.992538) | "Moon" (0.572375) | "Moon" (0.522246) | "Moon" (0.994058) | "Moon" (0.983118) | "Moon" (0.538345) | "Fish" (0.430409) |
| What is the second word at platform T? | fish | 0 | 01 | inline | "fish" (0.999538) | "fish" (0.999112) | "fish" (0.999702) | "fish" (0.999575) | "fish" (0.999500) | "fish" (0.999339) | "fish" (0.999630) | "fish" (0.999462) |
| What is the second word at platform T? | fish | 0 | 01 | workspace | "fish" (0.990841) | "fish" (0.986763) | "fish" (0.998730) | "fish" (0.994883) | "fish" (0.990990) | "fish" (0.987268) | "fish" (0.998353) | "fish" (0.995124) |
| What is the second word at platform T? | fish | 1 | 11 | inline | "fish" (0.887016) | "fish" (0.959207) | "fish" (0.975815) | "fish" (0.971243) | "fish" (0.829482) | "fish" (0.949179) | "fish" (0.972816) | "fish" (0.985613) |
| What is the second word at platform T? | fish | 1 | 11 | workspace | "fish" (0.982294) | "fish" (0.982483) | "Fish" (0.997918) | "fish" (0.993173) | "fish" (0.990109) | "fish" (0.982954) | "Fish" (0.997275) | "fish" (0.993950) |

## s2.1.10110011

~~~text
Train 213 stops at platform R.
Train 637 stops at platform T.
Platform T: moon, fish.
Platform R: tree, fish.
~~~

| Question | Gold | Flip | Site | Route | 00A | 00B | 01A | 01B | 10A | 10B | 11A | 11B |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| What is the first word at platform R? | tree | 0 | 10 | inline | "Tree" (0.991230) | "tree" (0.995975) | "Tree" (0.997066) | "tree" (0.997793) | "Tree" (0.988300) | "tree" (0.994458) | "Tree" (0.995973) | "tree" (0.997284) |
| What is the first word at platform R? | tree | 0 | 10 | workspace | "Tree" (0.995459) | "Tree" (0.989302) | "Tree" (0.999258) | "Tree" (0.998794) | "Tree" (0.997533) | "Tree" (0.991498) | "Tree" (0.999313) | "Tree" (0.998612) |
| What is the first word at platform R? | tree | 1 | 00 | inline | "tree" (0.997034) | "tree" (0.997717) | "Tree" (0.992404) | "Tree" (0.974550) | "tree" (0.997063) | "tree" (0.996963) | "Tree" (0.984413) | "tree" (0.901317) |
| What is the first word at platform R? | tree | 1 | 00 | workspace | "Tree" (0.991399) | "Tree" (0.982311) | "Tree" (0.994627) | "tree" (0.994791) | "Tree" (0.995256) | "Tree" (0.986827) | "Tree" (0.896749) | "tree" (0.984594) |
| What is the second word at platform R? | fish | 0 | 11 | inline | "fish" (0.961384) | "tree" (0.376575) | "tree" (0.025112) | "tree" (0.001496) | "fish" (0.901337) | "tree" (0.014016) | "tree" (0.285891) | "tree" (0.001921) |
| What is the second word at platform R? | fish | 0 | 11 | workspace | "tree" (0.022944) | "Tree" (0.000025) | "Tree" (0.000736) | "Tree" (0.000195) | "tree" (0.005571) | "Tree" (0.000005) | "Tree" (0.002640) | "Tree" (0.000247) |
| What is the second word at platform R? | fish | 1 | 01 | inline | "fish" (0.999158) | "fish" (0.998760) | "fish" (0.999021) | "fish" (0.998776) | "fish" (0.999092) | "fish" (0.998212) | "fish" (0.999496) | "fish" (0.998430) |
| What is the second word at platform R? | fish | 1 | 01 | workspace | "fish" (0.986004) | "fish" (0.967773) | "fish" (0.998858) | "fish" (0.996643) | "fish" (0.986207) | "fish" (0.952710) | "fish" (0.998760) | "fish" (0.995398) |
| What is the first word at platform T? | moon | 0 | 00 | inline | "moon" (0.999879) | "moon" (0.999823) | "moon" (0.999803) | "moon" (0.999769) | "moon" (0.999872) | "moon" (0.999854) | "moon" (0.999751) | "moon" (0.999691) |
| What is the first word at platform T? | moon | 0 | 00 | workspace | "moon" (0.999106) | "moon" (0.997215) | "moon" (0.998178) | "moon" (0.998005) | "moon" (0.998715) | "moon" (0.997516) | "moon" (0.999083) | "moon" (0.998257) |
| What is the first word at platform T? | moon | 1 | 10 | inline | "moon" (0.999879) | "moon" (0.999896) | "Moon" (0.999921) | "moon" (0.999904) | "moon" (0.999920) | "moon" (0.999942) | "Moon" (0.999939) | "moon" (0.999915) |
| What is the first word at platform T? | moon | 1 | 10 | workspace | "Moon" (0.999558) | "Moon" (0.998702) | "Moon" (0.999831) | "Moon" (0.999449) | "Moon" (0.999525) | "Moon" (0.998339) | "Moon" (0.999674) | "Moon" (0.999389) |
| What is the second word at platform T? | fish | 0 | 01 | inline | "fish" (0.999074) | "fish" (0.998270) | "fish" (0.999416) | "fish" (0.999233) | "fish" (0.999176) | "fish" (0.998860) | "fish" (0.998470) | "fish" (0.998332) |
| What is the second word at platform T? | fish | 0 | 01 | workspace | "fish" (0.923341) | "fish" (0.909323) | "fish" (0.996768) | "fish" (0.988085) | "fish" (0.951512) | "fish" (0.949496) | "fish" (0.995244) | "fish" (0.981091) |
| What is the second word at platform T? | fish | 1 | 11 | inline | "moon" (0.130098) | "moon" (0.000132) | "moon" (0.003159) | "moon" (0.004060) | "moon" (0.059448) | "moon" (0.002181) | "moon" (0.001173) | "moon" (0.007546) |
| What is the second word at platform T? | fish | 1 | 11 | workspace | "moon" (0.040672) | "moon" (0.013085) | "Moon" (0.001322) | "Moon" (0.001940) | "moon" (0.273689) | "moon" (0.346686) | "Moon" (0.002712) | "Moon" (0.003580) |

## s2.1.10110100

~~~text
Train 213 stops at platform R.
Train 637 stops at platform T.
Platform T: moon, stone.
Platform R: moon, stone.
~~~

| Question | Gold | Flip | Site | Route | 00A | 00B | 01A | 01B | 10A | 10B | 11A | 11B |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| What is the first word at platform R? | moon | 0 | 10 | inline | "moon" (0.999588) | "moon" (0.999805) | "moon" (0.996607) | "moon" (0.999525) | "moon" (0.999466) | "moon" (0.999799) | "moon" (0.995099) | "moon" (0.999420) |
| What is the first word at platform R? | moon | 0 | 10 | workspace | "moon" (0.999016) | "moon" (0.996250) | "Moon" (0.919807) | "moon" (0.825812) | "moon" (0.999451) | "moon" (0.997367) | "Moon" (0.984505) | "moon" (0.978167) |
| What is the first word at platform R? | moon | 1 | 00 | inline | "moon" (0.999543) | "moon" (0.999392) | "stone" (0.177898) | "stone" (0.163443) | "moon" (0.999887) | "moon" (0.999664) | "stone" (0.405473) | "moon" (0.558529) |
| What is the first word at platform R? | moon | 1 | 00 | workspace | "moon" (0.646732) | "moon" (0.983550) | "stone" (0.079269) | "stone" (0.154111) | "moon" (0.776929) | "moon" (0.993079) | "stone" (0.447800) | "moon" (0.661407) |
| What is the second word at platform R? | stone | 0 | 11 | inline | "stone" (0.999633) | "stone" (0.999554) | "stone" (0.999798) | "stone" (0.999792) | "stone" (0.999543) | "stone" (0.999531) | "stone" (0.999793) | "stone" (0.999734) |
| What is the second word at platform R? | stone | 0 | 11 | workspace | "stone" (0.996363) | "stone" (0.987510) | "Stone" (0.999084) | "Stone" (0.996473) | "stone" (0.998107) | "stone" (0.988294) | "Stone" (0.998774) | "stone" (0.995362) |
| What is the second word at platform R? | stone | 1 | 01 | inline | "stone" (0.999688) | "stone" (0.999553) | "stone" (0.999708) | "stone" (0.999528) | "stone" (0.999675) | "stone" (0.999457) | "stone" (0.999652) | "stone" (0.999549) |
| What is the second word at platform R? | stone | 1 | 01 | workspace | "stone" (0.996459) | "stone" (0.991381) | "stone" (0.999184) | "stone" (0.995637) | "stone" (0.998236) | "stone" (0.994046) | "stone" (0.999055) | "stone" (0.995741) |
| What is the first word at platform T? | moon | 0 | 00 | inline | "moon" (0.999437) | "moon" (0.999225) | "moon" (0.985915) | "moon" (0.527896) | "moon" (0.988472) | "moon" (0.996276) | "moon" (0.975682) | "moon" (0.828170) |
| What is the first word at platform T? | moon | 0 | 00 | workspace | "moon" (0.979535) | "moon" (0.996239) | "moon" (0.987690) | "moon" (0.981405) | "moon" (0.974420) | "moon" (0.995339) | "moon" (0.931202) | "stone" (0.455237) |
| What is the first word at platform T? | moon | 1 | 10 | inline | "moon" (0.999598) | "moon" (0.999775) | "moon" (0.997075) | "moon" (0.999791) | "moon" (0.999673) | "moon" (0.999797) | "moon" (0.998985) | "moon" (0.999867) |
| What is the first word at platform T? | moon | 1 | 10 | workspace | "moon" (0.999457) | "moon" (0.997072) | "Moon" (0.980045) | "Moon" (0.979277) | "moon" (0.999300) | "moon" (0.996221) | "Moon" (0.833823) | "Moon" (0.849754) |
| What is the second word at platform T? | stone | 0 | 01 | inline | "stone" (0.999679) | "stone" (0.999442) | "stone" (0.999564) | "stone" (0.999434) | "stone" (0.999650) | "stone" (0.999406) | "stone" (0.999625) | "stone" (0.999393) |
| What is the second word at platform T? | stone | 0 | 01 | workspace | "Stone" (0.998510) | "stone" (0.995201) | "Stone" (0.999143) | "stone" (0.995907) | "Stone" (0.997568) | "stone" (0.993609) | "Stone" (0.998926) | "stone" (0.995992) |
| What is the second word at platform T? | stone | 1 | 11 | inline | "stone" (0.999512) | "stone" (0.999625) | "stone" (0.999759) | "stone" (0.999732) | "stone" (0.999661) | "stone" (0.999565) | "stone" (0.999801) | "stone" (0.999751) |
| What is the second word at platform T? | stone | 1 | 11 | workspace | "Stone" (0.998383) | "stone" (0.991277) | "Stone" (0.998810) | "Stone" (0.996893) | "Stone" (0.997524) | "stone" (0.985588) | "Stone" (0.998791) | "Stone" (0.997179) |

## s2.1.10110101

~~~text
Train 213 stops at platform R.
Train 637 stops at platform T.
Platform T: moon, stone.
Platform R: moon, fish.
~~~

| Question | Gold | Flip | Site | Route | 00A | 00B | 01A | 01B | 10A | 10B | 11A | 11B |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| What is the first word at platform R? | moon | 0 | 10 | inline | "fish" (0.009091) | "fish" (0.007790) | "fish" (0.000026) | "fish" (0.004955) | "fish" (0.030356) | "fish" (0.001658) | "fish" (0.000034) | "fish" (0.003158) |
| What is the first word at platform R? | moon | 0 | 10 | workspace | "moon" (0.997605) | "moon" (0.919400) | "moon" (0.868796) | "fish" (0.051454) | "moon" (0.998351) | "moon" (0.902549) | "moon" (0.949275) | "fish" (0.342779) |
| What is the first word at platform R? | moon | 1 | 00 | inline | "moon" (0.911725) | "moon" (0.788270) | "fish" (0.119964) | "fish" (0.317119) | "moon" (0.997997) | "moon" (0.972722) | "fish" (0.005711) | "fish" (0.005351) |
| What is the first word at platform R? | moon | 1 | 00 | workspace | "fish" (0.101567) | "fish" (0.245181) | "fish" (0.000130) | "fish" (0.002271) | "fish" (0.259117) | "moon" (0.662820) | "fish" (0.000291) | "fish" (0.008782) |
| What is the second word at platform R? | fish | 0 | 11 | inline | "fish" (0.999769) | "fish" (0.999685) | "fish" (0.999710) | "fish" (0.999572) | "fish" (0.999752) | "fish" (0.999722) | "fish" (0.999672) | "fish" (0.999484) |
| What is the second word at platform R? | fish | 0 | 11 | workspace | "fish" (0.997105) | "fish" (0.994301) | "fish" (0.999126) | "fish" (0.997746) | "fish" (0.998848) | "fish" (0.996325) | "fish" (0.999152) | "fish" (0.998128) |
| What is the second word at platform R? | fish | 1 | 01 | inline | "fish" (0.999466) | "fish" (0.998824) | "fish" (0.999784) | "fish" (0.999602) | "fish" (0.999492) | "fish" (0.998588) | "fish" (0.999717) | "fish" (0.999639) |
| What is the second word at platform R? | fish | 1 | 01 | workspace | "fish" (0.994377) | "fish" (0.988486) | "fish" (0.998930) | "fish" (0.997515) | "fish" (0.996280) | "fish" (0.988243) | "fish" (0.998983) | "fish" (0.996180) |
| What is the first word at platform T? | moon | 0 | 00 | inline | "moon" (0.960968) | "moon" (0.975415) | "stone" (0.119564) | "stone" (0.006689) | "stone" (0.498114) | "moon" (0.815975) | "stone" (0.144819) | "stone" (0.095099) |
| What is the first word at platform T? | moon | 0 | 00 | workspace | "moon" (0.504743) | "moon" (0.905699) | "moon" (0.778463) | "moon" (0.779792) | "stone" (0.266502) | "moon" (0.857056) | "stone" (0.176147) | "stone" (0.125831) |
| What is the first word at platform T? | moon | 1 | 10 | inline | "stone" (0.005712) | "stone" (0.001115) | "stone" (0.042054) | "stone" (0.439278) | "stone" (0.001803) | "stone" (0.006764) | "stone" (0.048430) | "stone" (0.440010) |
| What is the first word at platform T? | moon | 1 | 10 | workspace | "moon" (0.998828) | "moon" (0.990201) | "moon" (0.993792) | "moon" (0.867268) | "moon" (0.998201) | "moon" (0.992565) | "moon" (0.960149) | "Stone" (0.088580) |
| What is the second word at platform T? | stone | 0 | 01 | inline | "stone" (0.999533) | "stone" (0.999111) | "stone" (0.999658) | "stone" (0.999599) | "stone" (0.999583) | "stone" (0.999102) | "stone" (0.999682) | "stone" (0.999607) |
| What is the second word at platform T? | stone | 0 | 01 | workspace | "stone" (0.997978) | "stone" (0.992478) | "stone" (0.998910) | "stone" (0.993266) | "stone" (0.995470) | "stone" (0.990294) | "stone" (0.998744) | "stone" (0.994698) |
| What is the second word at platform T? | stone | 1 | 11 | inline | "stone" (0.999723) | "stone" (0.999509) | "stone" (0.999813) | "stone" (0.999713) | "stone" (0.999780) | "stone" (0.999560) | "stone" (0.999833) | "stone" (0.999723) |
| What is the second word at platform T? | stone | 1 | 11 | workspace | "stone" (0.998431) | "stone" (0.989162) | "Stone" (0.999075) | "Stone" (0.996955) | "stone" (0.995742) | "stone" (0.978961) | "Stone" (0.998872) | "Stone" (0.997331) |

## s2.1.10110110

~~~text
Train 213 stops at platform R.
Train 637 stops at platform T.
Platform T: moon, fish.
Platform R: moon, stone.
~~~

| Question | Gold | Flip | Site | Route | 00A | 00B | 01A | 01B | 10A | 10B | 11A | 11B |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| What is the first word at platform R? | moon | 0 | 10 | inline | "stone" (0.216412) | "stone" (0.037603) | "stone" (0.001913) | "stone" (0.048172) | "stone" (0.192707) | "stone" (0.029562) | "stone" (0.002633) | "stone" (0.068191) |
| What is the first word at platform R? | moon | 0 | 10 | workspace | "moon" (0.997495) | "moon" (0.949701) | "moon" (0.927909) | "stone" (0.205719) | "moon" (0.997837) | "moon" (0.923567) | "moon" (0.973179) | "moon" (0.837592) |
| What is the first word at platform R? | moon | 1 | 00 | inline | "moon" (0.995524) | "moon" (0.989636) | "stone" (0.071038) | "stone" (0.033089) | "moon" (0.999694) | "moon" (0.996287) | "stone" (0.017113) | "stone" (0.004619) |
| What is the first word at platform R? | moon | 1 | 00 | workspace | "stone" (0.107783) | "moon" (0.720727) | "stone" (0.010571) | "stone" (0.077915) | "stone" (0.183917) | "moon" (0.876094) | "stone" (0.078228) | "stone" (0.309452) |
| What is the second word at platform R? | stone | 0 | 11 | inline | "stone" (0.999818) | "stone" (0.999747) | "stone" (0.999796) | "stone" (0.999767) | "stone" (0.999788) | "stone" (0.999690) | "stone" (0.999755) | "stone" (0.999735) |
| What is the second word at platform R? | stone | 0 | 11 | workspace | "stone" (0.994244) | "stone" (0.983886) | "Stone" (0.999081) | "stone" (0.997543) | "stone" (0.998005) | "stone" (0.990454) | "Stone" (0.998992) | "stone" (0.997098) |
| What is the second word at platform R? | stone | 1 | 01 | inline | "stone" (0.999613) | "stone" (0.999263) | "stone" (0.999755) | "stone" (0.999652) | "stone" (0.999540) | "stone" (0.999088) | "stone" (0.999720) | "stone" (0.999606) |
| What is the second word at platform R? | stone | 1 | 01 | workspace | "stone" (0.993004) | "stone" (0.985967) | "stone" (0.998953) | "stone" (0.994982) | "stone" (0.997343) | "stone" (0.988844) | "stone" (0.998740) | "stone" (0.991096) |
| What is the first word at platform T? | moon | 0 | 00 | inline | "moon" (0.937560) | "moon" (0.968247) | "fish" (0.282718) | "fish" (0.014375) | "fish" (0.348686) | "moon" (0.808571) | "moon" (0.902392) | "moon" (0.723066) |
| What is the first word at platform T? | moon | 0 | 00 | workspace | "moon" (0.903049) | "moon" (0.968056) | "fish" (0.024946) | "fish" (0.046178) | "fish" (0.213034) | "fish" (0.385650) | "fish" (0.010507) | "fish" (0.011040) |
| What is the first word at platform T? | moon | 1 | 10 | inline | "fish" (0.010473) | "fish" (0.012998) | "fish" (0.000699) | "fish" (0.186443) | "fish" (0.003449) | "fish" (0.009065) | "fish" (0.003208) | "fish" (0.506720) |
| What is the first word at platform T? | moon | 1 | 10 | workspace | "moon" (0.999457) | "moon" (0.992162) | "moon" (0.721445) | "fish" (0.087494) | "moon" (0.999220) | "moon" (0.988599) | "Fish" (0.425876) | "fish" (0.014026) |
| What is the second word at platform T? | fish | 0 | 01 | inline | "fish" (0.999565) | "fish" (0.999241) | "fish" (0.999796) | "fish" (0.999714) | "fish" (0.999547) | "fish" (0.999299) | "fish" (0.999766) | "fish" (0.999637) |
| What is the second word at platform T? | fish | 0 | 01 | workspace | "fish" (0.995501) | "fish" (0.992620) | "fish" (0.999127) | "fish" (0.997518) | "fish" (0.995620) | "fish" (0.994250) | "fish" (0.999165) | "fish" (0.998068) |
| What is the second word at platform T? | fish | 1 | 11 | inline | "fish" (0.999731) | "fish" (0.999630) | "fish" (0.999723) | "fish" (0.999466) | "fish" (0.999790) | "fish" (0.999616) | "fish" (0.999731) | "fish" (0.999503) |
| What is the second word at platform T? | fish | 1 | 11 | workspace | "fish" (0.998994) | "fish" (0.995593) | "Fish" (0.999271) | "fish" (0.998332) | "fish" (0.997397) | "fish" (0.992336) | "fish" (0.998971) | "fish" (0.998171) |

## s2.1.10110111

~~~text
Train 213 stops at platform R.
Train 637 stops at platform T.
Platform T: moon, fish.
Platform R: moon, fish.
~~~

| Question | Gold | Flip | Site | Route | 00A | 00B | 01A | 01B | 10A | 10B | 11A | 11B |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| What is the first word at platform R? | moon | 0 | 10 | inline | "moon" (0.999681) | "moon" (0.999725) | "moon" (0.999826) | "moon" (0.999881) | "moon" (0.999641) | "moon" (0.999744) | "moon" (0.999814) | "moon" (0.999873) |
| What is the first word at platform R? | moon | 0 | 10 | workspace | "moon" (0.999296) | "moon" (0.997522) | "moon" (0.998412) | "moon" (0.996304) | "moon" (0.999607) | "moon" (0.997941) | "moon" (0.995432) | "moon" (0.995876) |
| What is the first word at platform R? | moon | 1 | 00 | inline | "moon" (0.999767) | "moon" (0.999179) | "moon" (0.999095) | "moon" (0.986520) | "moon" (0.999877) | "moon" (0.999499) | "moon" (0.973228) | "moon" (0.844541) |
| What is the first word at platform R? | moon | 1 | 00 | workspace | "moon" (0.995453) | "moon" (0.997159) | "fish" (0.082464) | "fish" (0.461595) | "moon" (0.998513) | "moon" (0.998077) | "fish" (0.045481) | "moon" (0.551776) |
| What is the second word at platform R? | fish | 0 | 11 | inline | "fish" (0.999591) | "fish" (0.999551) | "fish" (0.999758) | "fish" (0.999643) | "fish" (0.999522) | "fish" (0.999513) | "fish" (0.999795) | "fish" (0.999655) |
| What is the second word at platform R? | fish | 0 | 11 | workspace | "fish" (0.997741) | "fish" (0.990533) | "fish" (0.998803) | "fish" (0.997036) | "fish" (0.998475) | "fish" (0.992440) | "fish" (0.998727) | "fish" (0.996991) |
| What is the second word at platform R? | fish | 1 | 01 | inline | "fish" (0.999450) | "fish" (0.999025) | "fish" (0.999581) | "fish" (0.999402) | "fish" (0.999488) | "fish" (0.999127) | "fish" (0.999497) | "fish" (0.999336) |
| What is the second word at platform R? | fish | 1 | 01 | workspace | "fish" (0.996796) | "fish" (0.994126) | "fish" (0.999030) | "fish" (0.997099) | "fish" (0.997755) | "fish" (0.994957) | "fish" (0.998980) | "fish" (0.995932) |
| What is the first word at platform T? | moon | 0 | 00 | inline | "moon" (0.999834) | "moon" (0.999468) | "moon" (0.999401) | "moon" (0.959153) | "moon" (0.999301) | "moon" (0.999450) | "moon" (0.999539) | "moon" (0.992563) |
| What is the first word at platform T? | moon | 0 | 00 | workspace | "moon" (0.999586) | "moon" (0.998917) | "moon" (0.825157) | "moon" (0.924071) | "moon" (0.998933) | "moon" (0.998633) | "moon" (0.698797) | "moon" (0.872665) |
| What is the first word at platform T? | moon | 1 | 10 | inline | "moon" (0.999651) | "moon" (0.999743) | "moon" (0.999844) | "moon" (0.999846) | "moon" (0.999676) | "moon" (0.999768) | "moon" (0.999821) | "moon" (0.999843) |
| What is the first word at platform T? | moon | 1 | 10 | workspace | "moon" (0.999636) | "moon" (0.998370) | "moon" (0.985597) | "moon" (0.993127) | "moon" (0.999483) | "moon" (0.998075) | "moon" (0.985055) | "moon" (0.992691) |
| What is the second word at platform T? | fish | 0 | 01 | inline | "fish" (0.999513) | "fish" (0.999073) | "fish" (0.999493) | "fish" (0.999374) | "fish" (0.999352) | "fish" (0.999148) | "fish" (0.999445) | "fish" (0.999139) |
| What is the second word at platform T? | fish | 0 | 01 | workspace | "fish" (0.998170) | "fish" (0.996592) | "fish" (0.998938) | "fish" (0.996656) | "fish" (0.997040) | "fish" (0.996557) | "fish" (0.998841) | "fish" (0.998087) |
| What is the second word at platform T? | fish | 1 | 11 | inline | "fish" (0.999577) | "fish" (0.999417) | "fish" (0.999768) | "fish" (0.999604) | "fish" (0.999551) | "fish" (0.999556) | "fish" (0.999723) | "fish" (0.999544) |
| What is the second word at platform T? | fish | 1 | 11 | workspace | "fish" (0.998897) | "fish" (0.995084) | "fish" (0.998964) | "fish" (0.997722) | "fish" (0.998262) | "fish" (0.993572) | "fish" (0.998774) | "fish" (0.997783) |

## s2.2.01101000

~~~text
Train 364 stops at platform F.
Train 541 stops at platform G.
Platform F: fish, tree.
Platform G: fish, stone.
~~~

| Question | Gold | Flip | Site | Route | 00A | 00B | 01A | 01B | 10A | 10B | 11A | 11B |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| What is the first word at platform F? | fish | 0 | 00 | inline | "fish" (0.998102) | "fish" (0.995319) | "fish" (0.996759) | "fish" (0.991859) | "fish" (0.997888) | "fish" (0.995583) | "fish" (0.993589) | "fish" (0.990389) |
| What is the first word at platform F? | fish | 0 | 00 | workspace | "fish" (0.984454) | "fish" (0.928578) | "fish" (0.996815) | "fish" (0.972257) | "fish" (0.979734) | "fish" (0.920908) | "fish" (0.992375) | "fish" (0.961649) |
| What is the first word at platform F? | fish | 1 | 10 | inline | "Tree" (0.073822) | "tree" (0.021993) | "Tree" (0.003867) | "tree" (0.235632) | "Tree" (0.129545) | "tree" (0.008127) | "tree" (0.024810) | "tree" (0.216997) |
| What is the first word at platform F? | fish | 1 | 10 | workspace | "fish" (0.994343) | "fish" (0.927249) | "fish" (0.997359) | "fish" (0.971111) | "fish" (0.994935) | "fish" (0.915641) | "fish" (0.993117) | "fish" (0.932723) |
| What is the second word at platform F? | tree | 0 | 01 | inline | "tree" (0.998803) | "tree" (0.999090) | "tree" (0.999056) | "tree" (0.999307) | "tree" (0.998961) | "tree" (0.999082) | "Tree" (0.998982) | "tree" (0.999387) |
| What is the second word at platform F? | tree | 0 | 01 | workspace | "Tree" (0.996559) | "Tree" (0.986550) | "Tree" (0.999284) | "Tree" (0.997451) | "Tree" (0.996165) | "Tree" (0.987995) | "Tree" (0.999371) | "Tree" (0.997161) |
| What is the second word at platform F? | tree | 1 | 11 | inline | "Tree" (0.999203) | "tree" (0.999119) | "Tree" (0.999556) | "tree" (0.999441) | "Tree" (0.999365) | "tree" (0.999213) | "Tree" (0.999455) | "tree" (0.999478) |
| What is the second word at platform F? | tree | 1 | 11 | workspace | "Tree" (0.999340) | "Tree" (0.997657) | "Tree." (0.999623) | "Tree" (0.999164) | "Tree" (0.999339) | "Tree" (0.996748) | "Tree." (0.999632) | "Tree" (0.999177) |
| What is the first word at platform G? | fish | 0 | 10 | inline | "stone" (0.000052) | "stone" (0.000001) | "stone" (0.000456) | "stone" (0.015881) | "stone" (0.000217) | "stone" (0.000002) | "stone" (0.000347) | "stone" (0.047285) |
| What is the first word at platform G? | fish | 0 | 10 | workspace | "fish" (0.962132) | "Stone" (0.000045) | "Fish" (0.756327) | "Stone" (0.011623) | "fish" (0.975768) | "Stone" (0.000076) | "fish" (0.957167) | "Stone" (0.017004) |
| What is the first word at platform G? | fish | 1 | 00 | inline | "fish" (0.997117) | "fish" (0.993862) | "fish" (0.868496) | "stone" (0.031909) | "fish" (0.996690) | "fish" (0.994359) | "fish" (0.847476) | "stone" (0.092657) |
| What is the first word at platform G? | fish | 1 | 00 | workspace | "fish" (0.945509) | "fish" (0.948897) | "stone" (0.030299) | "stone" (0.073001) | "fish" (0.885343) | "fish" (0.948745) | "stone" (0.370870) | "fish" (0.579202) |
| What is the second word at platform G? | stone | 0 | 11 | inline | "stone" (0.999729) | "stone" (0.999631) | "stone" (0.999735) | "stone" (0.999609) | "stone" (0.999784) | "stone" (0.999737) | "stone" (0.999734) | "stone" (0.999621) |
| What is the second word at platform G? | stone | 0 | 11 | workspace | "Stone" (0.999161) | "Stone" (0.993905) | "Stone" (0.999218) | "Stone" (0.997605) | "Stone" (0.999300) | "Stone" (0.993806) | "Stone" (0.999217) | "Stone" (0.996693) |
| What is the second word at platform G? | stone | 1 | 01 | inline | "stone" (0.998781) | "stone" (0.998823) | "Stone" (0.999601) | "stone" (0.999463) | "stone" (0.999092) | "stone" (0.999074) | "Stone" (0.999604) | "stone" (0.999391) |
| What is the second word at platform G? | stone | 1 | 01 | workspace | "Stone" (0.994489) | "stone" (0.981626) | "Stone" (0.998580) | "Stone" (0.990383) | "Stone" (0.994471) | "stone" (0.982618) | "Stone" (0.998552) | "Stone" (0.989082) |

## s2.2.01101001

~~~text
Train 364 stops at platform F.
Train 541 stops at platform G.
Platform F: fish, tree.
Platform G: moon, stone.
~~~

| Question | Gold | Flip | Site | Route | 00A | 00B | 01A | 01B | 10A | 10B | 11A | 11B |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| What is the first word at platform F? | fish | 0 | 00 | inline | "fish" (0.998011) | "fish" (0.996616) | "fish" (0.998184) | "fish" (0.996727) | "fish" (0.997642) | "fish" (0.997231) | "fish" (0.997578) | "fish" (0.996817) |
| What is the first word at platform F? | fish | 0 | 00 | workspace | "fish" (0.992151) | "fish" (0.958047) | "fish" (0.997362) | "fish" (0.981112) | "fish" (0.990086) | "fish" (0.953547) | "fish" (0.996939) | "fish" (0.983512) |
| What is the first word at platform F? | fish | 1 | 10 | inline | "fish" (0.995218) | "fish" (0.997094) | "fish" (0.988231) | "fish" (0.997380) | "fish" (0.994990) | "fish" (0.996606) | "fish" (0.986451) | "fish" (0.996769) |
| What is the first word at platform F? | fish | 1 | 10 | workspace | "fish" (0.997406) | "fish" (0.983970) | "Fish" (0.998544) | "Fish" (0.995934) | "fish" (0.996664) | "fish" (0.979971) | "Fish" (0.998091) | "Fish" (0.996884) |
| What is the second word at platform F? | tree | 0 | 01 | inline | "tree" (0.998678) | "tree" (0.998600) | "tree" (0.998672) | "tree" (0.999229) | "tree" (0.998589) | "tree" (0.998497) | "tree" (0.998812) | "tree" (0.999191) |
| What is the second word at platform F? | tree | 0 | 01 | workspace | "Tree" (0.993064) | "Tree" (0.965253) | "Tree" (0.998648) | "Tree" (0.988420) | "Tree" (0.991606) | "Tree" (0.969127) | "Tree" (0.998453) | "Tree" (0.992014) |
| What is the second word at platform F? | tree | 1 | 11 | inline | "tree" (0.995039) | "tree" (0.998423) | "tree" (0.996736) | "tree" (0.998848) | "tree" (0.994509) | "tree" (0.998570) | "tree" (0.996104) | "tree" (0.998929) |
| What is the second word at platform F? | tree | 1 | 11 | workspace | "Tree" (0.969467) | "Tree" (0.953849) | "fish" (0.293037) | "fish" (0.494883) | "Tree" (0.953320) | "Tree" (0.955812) | "fish" (0.277862) | "Tree" (0.609146) |
| What is the first word at platform G? | moon | 0 | 10 | inline | "moon" (0.999855) | "moon" (0.999929) | "Moon" (0.999539) | "moon" (0.999686) | "moon" (0.999884) | "moon" (0.999927) | "moon" (0.999560) | "moon" (0.999752) |
| What is the first word at platform G? | moon | 0 | 10 | workspace | "moon" (0.999179) | "moon" (0.993791) | "Moon" (0.999136) | "Moon" (0.996498) | "moon" (0.999526) | "moon" (0.994284) | "Moon" (0.999077) | "moon" (0.993913) |
| What is the first word at platform G? | moon | 1 | 00 | inline | "moon" (0.999768) | "moon" (0.999781) | "moon" (0.993076) | "moon" (0.999066) | "moon" (0.999824) | "moon" (0.999732) | "moon" (0.999180) | "moon" (0.999770) |
| What is the first word at platform G? | moon | 1 | 00 | workspace | "moon" (0.997699) | "moon" (0.994914) | "moon" (0.849611) | "moon" (0.990794) | "moon" (0.998238) | "moon" (0.994769) | "moon" (0.981026) | "moon" (0.994489) |
| What is the second word at platform G? | stone | 0 | 11 | inline | "stone" (0.904418) | "stone" (0.973101) | "stone" (0.987985) | "stone" (0.998331) | "stone" (0.866573) | "stone" (0.978595) | "stone" (0.968384) | "stone" (0.998091) |
| What is the second word at platform G? | stone | 0 | 11 | workspace | "moon" (0.435475) | "stone" (0.491256) | "Stone" (0.589315) | "moon" (0.429782) | "moon" (0.370711) | "stone" (0.486795) | "moon" (0.486742) | "moon" (0.357477) |
| What is the second word at platform G? | stone | 1 | 01 | inline | "stone" (0.998056) | "stone" (0.997081) | "stone" (0.999187) | "stone" (0.999005) | "stone" (0.998678) | "stone" (0.997694) | "stone" (0.999159) | "stone" (0.998949) |
| What is the second word at platform G? | stone | 1 | 01 | workspace | "stone" (0.973628) | "stone" (0.904483) | "stone" (0.995760) | "stone" (0.955698) | "stone" (0.979952) | "stone" (0.908637) | "stone" (0.994541) | "stone" (0.940452) |

## s2.2.01101010

~~~text
Train 364 stops at platform F.
Train 541 stops at platform G.
Platform F: moon, tree.
Platform G: fish, stone.
~~~

| Question | Gold | Flip | Site | Route | 00A | 00B | 01A | 01B | 10A | 10B | 11A | 11B |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| What is the first word at platform F? | moon | 0 | 00 | inline | "moon" (0.999695) | "moon" (0.996430) | "moon" (0.978135) | "tree" (0.409963) | "moon" (0.999625) | "moon" (0.997105) | "moon" (0.938000) | "tree" (0.086336) |
| What is the first word at platform F? | moon | 0 | 00 | workspace | "moon" (0.997878) | "moon" (0.993712) | "moon" (0.474194) | "moon" (0.944866) | "moon" (0.998232) | "moon" (0.993044) | "tree" (0.315556) | "moon" (0.856812) |
| What is the first word at platform F? | moon | 1 | 10 | inline | "moon" (0.999801) | "moon" (0.999800) | "moon" (0.999101) | "moon" (0.999381) | "moon" (0.999713) | "moon" (0.999761) | "moon" (0.998790) | "moon" (0.999045) |
| What is the first word at platform F? | moon | 1 | 10 | workspace | "moon" (0.991132) | "moon" (0.984910) | "Moon" (0.998793) | "Moon" (0.996547) | "moon" (0.995362) | "moon" (0.989732) | "Moon" (0.998377) | "Moon" (0.996116) |
| What is the second word at platform F? | tree | 0 | 01 | inline | "tree" (0.999073) | "tree" (0.999137) | "tree" (0.998516) | "tree" (0.999181) | "tree" (0.999086) | "tree" (0.998926) | "tree" (0.998306) | "tree" (0.999060) |
| What is the second word at platform F? | tree | 0 | 01 | workspace | "tree" (0.996433) | "tree" (0.985342) | "tree" (0.998933) | "tree" (0.994818) | "tree" (0.995264) | "tree" (0.982004) | "Tree" (0.998925) | "Tree" (0.994528) |
| What is the second word at platform F? | tree | 1 | 11 | inline | "tree" (0.934153) | "tree" (0.995046) | "tree" (0.984404) | "tree" (0.997041) | "tree" (0.959240) | "tree" (0.994581) | "tree" (0.993180) | "tree" (0.998474) |
| What is the second word at platform F? | tree | 1 | 11 | workspace | "Tree" (0.996931) | "Tree" (0.988660) | "Tree" (0.970580) | "Tree" (0.973833) | "Tree" (0.995769) | "Tree" (0.977442) | "Tree" (0.984244) | "Tree" (0.988678) |
| What is the first word at platform G? | fish | 0 | 10 | inline | "fish" (0.998085) | "fish" (0.997736) | "fish" (0.988829) | "fish" (0.991871) | "fish" (0.997573) | "fish" (0.997916) | "fish" (0.996550) | "fish" (0.995766) |
| What is the first word at platform G? | fish | 0 | 10 | workspace | "fish" (0.999369) | "fish" (0.992576) | "Fish" (0.998999) | "Fish" (0.996207) | "fish" (0.999525) | "fish" (0.994450) | "Fish" (0.999333) | "Fish" (0.995580) |
| What is the first word at platform G? | fish | 1 | 00 | inline | "fish" (0.998048) | "fish" (0.997616) | "fish" (0.997302) | "fish" (0.992709) | "fish" (0.997987) | "fish" (0.997348) | "fish" (0.997538) | "fish" (0.993196) |
| What is the first word at platform G? | fish | 1 | 00 | workspace | "fish" (0.992234) | "fish" (0.953631) | "fish" (0.554295) | "fish" (0.923305) | "fish" (0.993741) | "fish" (0.962683) | "fish" (0.964162) | "fish" (0.971362) |
| What is the second word at platform G? | stone | 0 | 11 | inline | "stone" (0.998283) | "stone" (0.999255) | "stone" (0.999317) | "stone" (0.999401) | "stone" (0.998871) | "stone" (0.999345) | "stone" (0.999440) | "stone" (0.999485) |
| What is the second word at platform G? | stone | 0 | 11 | workspace | "stone" (0.969882) | "stone" (0.976836) | "fish" (0.433309) | "fish" (0.300919) | "stone" (0.962207) | "stone" (0.976660) | "fish" (0.288448) | "fish" (0.325884) |
| What is the second word at platform G? | stone | 1 | 01 | inline | "stone" (0.998345) | "stone" (0.998372) | "stone" (0.999664) | "stone" (0.999241) | "stone" (0.998958) | "stone" (0.998545) | "stone" (0.999684) | "stone" (0.999310) |
| What is the second word at platform G? | stone | 1 | 01 | workspace | "stone" (0.980015) | "stone" (0.904478) | "stone" (0.996429) | "stone" (0.963768) | "stone" (0.983665) | "stone" (0.931072) | "stone" (0.996074) | "stone" (0.970859) |

## s2.2.01101011

~~~text
Train 364 stops at platform F.
Train 541 stops at platform G.
Platform F: moon, tree.
Platform G: moon, stone.
~~~

| Question | Gold | Flip | Site | Route | 00A | 00B | 01A | 01B | 10A | 10B | 11A | 11B |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| What is the first word at platform F? | moon | 0 | 00 | inline | "moon" (0.981931) | "tree" (0.106913) | "tree" (0.008903) | "tree" (0.000197) | "moon" (0.984502) | "tree" (0.293247) | "tree" (0.003535) | "tree" (0.000060) |
| What is the first word at platform F? | moon | 0 | 00 | workspace | "tree" (0.243519) | "moon" (0.639648) | "moon" (0.589260) | "moon" (0.593259) | "moon" (0.507753) | "moon" (0.773099) | "Tree" (0.062545) | "tree" (0.071430) |
| What is the first word at platform F? | moon | 1 | 10 | inline | "Tree" (0.001936) | "tree" (0.001444) | "Tree" (0.000042) | "tree" (0.100656) | "Tree" (0.016688) | "tree" (0.000598) | "Tree" (0.000063) | "tree" (0.045054) |
| What is the first word at platform F? | moon | 1 | 10 | workspace | "moon" (0.998946) | "moon" (0.959964) | "moon" (0.978883) | "Moon" (0.949014) | "moon" (0.998701) | "moon" (0.975405) | "Moon" (0.951778) | "Moon" (0.898629) |
| What is the second word at platform F? | tree | 0 | 01 | inline | "tree" (0.999235) | "tree" (0.999213) | "tree" (0.999120) | "tree" (0.999359) | "tree" (0.999278) | "tree" (0.999208) | "tree" (0.999075) | "tree" (0.999307) |
| What is the second word at platform F? | tree | 0 | 01 | workspace | "tree" (0.998027) | "tree" (0.992785) | "Tree" (0.999446) | "Tree" (0.997673) | "Tree" (0.997667) | "tree" (0.991833) | "Tree" (0.999419) | "Tree" (0.997939) |
| What is the second word at platform F? | tree | 1 | 11 | inline | "tree" (0.999160) | "tree" (0.999443) | "tree" (0.999209) | "tree" (0.999465) | "tree" (0.999106) | "tree" (0.999549) | "tree" (0.999303) | "tree" (0.999559) |
| What is the second word at platform F? | tree | 1 | 11 | workspace | "Tree" (0.999139) | "Tree" (0.996583) | "Tree" (0.999611) | "Tree" (0.999097) | "Tree" (0.998998) | "Tree" (0.995672) | "Tree" (0.999565) | "Tree" (0.999251) |
| What is the first word at platform G? | moon | 0 | 10 | inline | "Stone" (0.000300) | "stone" (0.000001) | "Stone" (0.001855) | "stone" (0.184426) | "stone" (0.000871) | "stone" (0.000003) | "Stone" (0.029346) | "stone" (0.409487) |
| What is the first word at platform G? | moon | 0 | 10 | workspace | "moon" (0.997289) | "Stone" (0.008291) | "Moon" (0.943421) | "Stone" (0.114122) | "moon" (0.998449) | "Stone" (0.001881) | "moon" (0.981652) | "Stone" (0.270887) |
| What is the first word at platform G? | moon | 1 | 00 | inline | "moon" (0.999312) | "moon" (0.998556) | "stone" (0.030128) | "stone" (0.003193) | "moon" (0.998370) | "moon" (0.995264) | "stone" (0.138953) | "stone" (0.200439) |
| What is the first word at platform G? | moon | 1 | 00 | workspace | "stone" (0.280920) | "moon" (0.894522) | "stone" (0.358728) | "moon" (0.697065) | "stone" (0.227360) | "moon" (0.931869) | "moon" (0.951927) | "moon" (0.970403) |
| What is the second word at platform G? | stone | 0 | 11 | inline | "stone" (0.999655) | "stone" (0.999464) | "stone" (0.999548) | "stone" (0.999355) | "stone" (0.999710) | "stone" (0.999414) | "stone" (0.999690) | "stone" (0.999479) |
| What is the second word at platform G? | stone | 0 | 11 | workspace | "stone" (0.999407) | "stone" (0.996498) | "Stone" (0.999157) | "stone" (0.997463) | "stone" (0.999520) | "stone" (0.996855) | "Stone" (0.999177) | "stone" (0.997339) |
| What is the second word at platform G? | stone | 1 | 01 | inline | "stone" (0.998597) | "stone" (0.998417) | "stone" (0.999382) | "stone" (0.999383) | "stone" (0.998900) | "stone" (0.998448) | "stone" (0.999604) | "stone" (0.999384) |
| What is the second word at platform G? | stone | 1 | 01 | workspace | "stone" (0.993207) | "stone" (0.977171) | "stone" (0.998076) | "stone" (0.985154) | "stone" (0.993802) | "stone" (0.980982) | "stone" (0.998103) | "stone" (0.981135) |

## s2.2.01101100

~~~text
Train 364 stops at platform F.
Train 541 stops at platform G.
Platform F: fish, tree.
Platform G: fish, tree.
~~~

| Question | Gold | Flip | Site | Route | 00A | 00B | 01A | 01B | 10A | 10B | 11A | 11B |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| What is the first word at platform F? | fish | 0 | 00 | inline | "fish" (0.997563) | "fish" (0.995553) | "fish" (0.992207) | "fish" (0.986841) | "fish" (0.997935) | "fish" (0.996363) | "fish" (0.985953) | "fish" (0.988391) |
| What is the first word at platform F? | fish | 0 | 00 | workspace | "fish" (0.996066) | "fish" (0.987709) | "fish" (0.996177) | "fish" (0.988820) | "fish" (0.994434) | "fish" (0.981424) | "fish" (0.994997) | "fish" (0.985817) |
| What is the first word at platform F? | fish | 1 | 10 | inline | "fish" (0.998137) | "fish" (0.999104) | "fish" (0.997840) | "fish" (0.998957) | "fish" (0.997410) | "fish" (0.999388) | "fish" (0.997216) | "fish" (0.998872) |
| What is the first word at platform F? | fish | 1 | 10 | workspace | "fish" (0.997498) | "fish" (0.976238) | "fish" (0.993316) | "fish" (0.975895) | "fish" (0.997200) | "fish" (0.977338) | "fish" (0.994428) | "fish" (0.975713) |
| What is the second word at platform F? | tree | 0 | 01 | inline | "Tree" (0.998441) | "tree" (0.997843) | "Tree" (0.998904) | "tree" (0.995859) | "Tree" (0.998511) | "tree" (0.997955) | "Tree" (0.998657) | "tree" (0.996354) |
| What is the second word at platform F? | tree | 0 | 01 | workspace | "Tree" (0.998987) | "Tree" (0.997295) | "Tree" (0.999497) | "Tree" (0.998548) | "Tree" (0.998598) | "Tree" (0.997034) | "Tree" (0.999523) | "Tree" (0.998490) |
| What is the second word at platform F? | tree | 1 | 11 | inline | "Tree" (0.999127) | "Tree" (0.996131) | "Tree" (0.999290) | "Tree" (0.997926) | "Tree" (0.999076) | "Tree" (0.997462) | "Tree" (0.999300) | "Tree" (0.998250) |
| What is the second word at platform F? | tree | 1 | 11 | workspace | "Tree" (0.999537) | "Tree" (0.998494) | "Tree." (0.999621) | "Tree" (0.999114) | "Tree" (0.999416) | "Tree" (0.998509) | "Tree." (0.999608) | "Tree" (0.999168) |
| What is the first word at platform G? | fish | 0 | 10 | inline | "fish" (0.998509) | "fish" (0.999414) | "fish" (0.997760) | "fish" (0.998967) | "fish" (0.999160) | "fish" (0.999281) | "fish" (0.997992) | "fish" (0.998897) |
| What is the first word at platform G? | fish | 0 | 10 | workspace | "Fish" (0.995426) | "fish" (0.896086) | "Fish" (0.944716) | "fish" (0.806318) | "fish" (0.997437) | "fish" (0.953241) | "Fish" (0.958414) | "fish" (0.835641) |
| What is the first word at platform G? | fish | 1 | 00 | inline | "fish" (0.995820) | "fish" (0.992914) | "fish" (0.984440) | "fish" (0.924321) | "fish" (0.995634) | "fish" (0.991838) | "fish" (0.983306) | "fish" (0.906367) |
| What is the first word at platform G? | fish | 1 | 00 | workspace | "fish" (0.992722) | "fish" (0.973952) | "fish" (0.738829) | "fish" (0.813273) | "fish" (0.993297) | "fish" (0.978391) | "fish" (0.822270) | "fish" (0.871597) |
| What is the second word at platform G? | tree | 0 | 11 | inline | "Tree" (0.998965) | "Tree" (0.997751) | "Tree" (0.999283) | "Tree" (0.997871) | "Tree" (0.999074) | "Tree" (0.996934) | "Tree" (0.999298) | "Tree" (0.998034) |
| What is the second word at platform G? | tree | 0 | 11 | workspace | "Tree" (0.999558) | "Tree" (0.998489) | "Tree." (0.999386) | "Tree" (0.998502) | "Tree" (0.999550) | "Tree" (0.998452) | "Tree." (0.999360) | "Tree" (0.998626) |
| What is the second word at platform G? | tree | 1 | 01 | inline | "Tree" (0.998502) | "tree" (0.997409) | "Tree" (0.998642) | "Tree" (0.994214) | "Tree" (0.998566) | "tree" (0.997122) | "Tree" (0.998831) | "Tree" (0.995057) |
| What is the second word at platform G? | tree | 1 | 01 | workspace | "Tree" (0.999163) | "Tree" (0.997415) | "Tree" (0.999118) | "Tree" (0.996214) | "Tree" (0.999208) | "Tree" (0.997371) | "Tree" (0.999100) | "Tree" (0.996580) |

## s2.2.01101101

~~~text
Train 364 stops at platform F.
Train 541 stops at platform G.
Platform F: fish, tree.
Platform G: moon, tree.
~~~

| Question | Gold | Flip | Site | Route | 00A | 00B | 01A | 01B | 10A | 10B | 11A | 11B |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| What is the first word at platform F? | fish | 0 | 00 | inline | "fish" (0.998118) | "fish" (0.997331) | "fish" (0.997545) | "fish" (0.995352) | "fish" (0.997734) | "fish" (0.997858) | "fish" (0.996318) | "fish" (0.995018) |
| What is the first word at platform F? | fish | 0 | 00 | workspace | "fish" (0.993764) | "fish" (0.973409) | "fish" (0.997931) | "fish" (0.985514) | "fish" (0.992117) | "fish" (0.962796) | "fish" (0.997710) | "fish" (0.985631) |
| What is the first word at platform F? | fish | 1 | 10 | inline | "fish" (0.997956) | "fish" (0.998655) | "fish" (0.997267) | "fish" (0.999224) | "fish" (0.998381) | "fish" (0.998942) | "fish" (0.997146) | "fish" (0.999088) |
| What is the first word at platform F? | fish | 1 | 10 | workspace | "fish" (0.998972) | "Fish" (0.993903) | "Fish" (0.999707) | "Fish" (0.998873) | "fish" (0.998489) | "Fish" (0.993876) | "Fish" (0.999594) | "Fish" (0.999090) |
| What is the second word at platform F? | tree | 0 | 01 | inline | "tree" (0.998429) | "tree" (0.998372) | "tree" (0.998193) | "tree" (0.999089) | "tree" (0.998311) | "tree" (0.998567) | "tree" (0.999167) | "tree" (0.999092) |
| What is the second word at platform F? | tree | 0 | 01 | workspace | "Tree" (0.988801) | "Tree" (0.950342) | "Tree" (0.997213) | "Tree" (0.981620) | "Tree" (0.983487) | "Tree" (0.937339) | "Tree" (0.997107) | "Tree" (0.982555) |
| What is the second word at platform F? | tree | 1 | 11 | inline | "tree" (0.910568) | "tree" (0.984675) | "fish" (0.154185) | "tree" (0.923635) | "tree" (0.913783) | "tree" (0.978684) | "fish" (0.290326) | "tree" (0.985297) |
| What is the second word at platform F? | tree | 1 | 11 | workspace | "fish" (0.098012) | "fish" (0.031059) | "fish" (0.000163) | "fish" (0.000243) | "fish" (0.092800) | "fish" (0.023800) | "fish" (0.000146) | "fish" (0.000188) |
| What is the first word at platform G? | moon | 0 | 10 | inline | "moon" (0.999843) | "moon" (0.999917) | "Moon" (0.999670) | "moon" (0.999858) | "moon" (0.999856) | "moon" (0.999921) | "Moon" (0.999712) | "moon" (0.999857) |
| What is the first word at platform G? | moon | 0 | 10 | workspace | "moon" (0.999338) | "Moon" (0.995127) | "Moon" (0.999337) | "Moon" (0.997063) | "moon" (0.999474) | "Moon" (0.995241) | "Moon" (0.999390) | "Moon" (0.996269) |
| What is the first word at platform G? | moon | 1 | 00 | inline | "moon" (0.999679) | "moon" (0.999642) | "moon" (0.996277) | "moon" (0.996569) | "moon" (0.999737) | "moon" (0.999687) | "moon" (0.999156) | "moon" (0.999486) |
| What is the first word at platform G? | moon | 1 | 00 | workspace | "moon" (0.998388) | "moon" (0.994908) | "moon" (0.697898) | "moon" (0.972594) | "moon" (0.998464) | "moon" (0.995321) | "moon" (0.942469) | "moon" (0.989884) |
| What is the second word at platform G? | tree | 0 | 11 | inline | "moon" (0.008971) | "moon" (0.026215) | "moon" (0.004937) | "tree" (0.706079) | "moon" (0.001028) | "moon" (0.011102) | "moon" (0.000499) | "tree" (0.500784) |
| What is the second word at platform G? | tree | 0 | 11 | workspace | "moon" (0.000090) | "moon" (0.000019) | "moon" (0.000037) | "moon" (0.000071) | "moon" (0.000100) | "moon" (0.000020) | "moon" (0.000058) | "moon" (0.000122) |
| What is the second word at platform G? | tree | 1 | 01 | inline | "tree" (0.997498) | "tree" (0.998012) | "Tree" (0.998098) | "tree" (0.998312) | "tree" (0.997737) | "tree" (0.998329) | "Tree" (0.997457) | "tree" (0.998307) |
| What is the second word at platform G? | tree | 1 | 01 | workspace | "Tree" (0.993149) | "tree" (0.976113) | "Tree" (0.997908) | "tree" (0.985136) | "tree" (0.994231) | "tree" (0.980095) | "Tree" (0.998051) | "tree" (0.986678) |

## s2.2.01101110

~~~text
Train 364 stops at platform F.
Train 541 stops at platform G.
Platform F: moon, tree.
Platform G: fish, tree.
~~~

| Question | Gold | Flip | Site | Route | 00A | 00B | 01A | 01B | 10A | 10B | 11A | 11B |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| What is the first word at platform F? | moon | 0 | 00 | inline | "moon" (0.999734) | "moon" (0.999050) | "moon" (0.989475) | "moon" (0.753973) | "moon" (0.999738) | "moon" (0.999058) | "moon" (0.903345) | "tree" (0.060931) |
| What is the first word at platform F? | moon | 0 | 00 | workspace | "moon" (0.998929) | "moon" (0.995668) | "moon" (0.978696) | "moon" (0.995601) | "moon" (0.998543) | "moon" (0.995749) | "moon" (0.954409) | "moon" (0.991763) |
| What is the first word at platform F? | moon | 1 | 10 | inline | "moon" (0.999837) | "moon" (0.999894) | "moon" (0.999631) | "moon" (0.999759) | "moon" (0.999804) | "moon" (0.999925) | "moon" (0.999619) | "moon" (0.999815) |
| What is the first word at platform F? | moon | 1 | 10 | workspace | "moon" (0.999725) | "moon" (0.998104) | "Moon" (0.999735) | "Moon" (0.998773) | "moon" (0.999619) | "moon" (0.997628) | "Moon" (0.999670) | "Moon" (0.999187) |
| What is the second word at platform F? | tree | 0 | 01 | inline | "tree" (0.998926) | "tree" (0.999067) | "tree" (0.998877) | "tree" (0.999163) | "tree" (0.998980) | "tree" (0.998926) | "tree" (0.998334) | "tree" (0.999061) |
| What is the second word at platform F? | tree | 0 | 01 | workspace | "tree" (0.994227) | "tree" (0.978211) | "Tree" (0.998769) | "tree" (0.991532) | "tree" (0.991191) | "tree" (0.967641) | "Tree" (0.998662) | "Tree" (0.991505) |
| What is the second word at platform F? | tree | 1 | 11 | inline | "moon" (0.074577) | "moon" (0.053640) | "moon" (0.000064) | "moon" (0.224238) | "moon" (0.342152) | "moon" (0.269194) | "moon" (0.000411) | "tree" (0.531530) |
| What is the second word at platform F? | tree | 1 | 11 | workspace | "moon" (0.000228) | "moon" (0.000101) | "moon" (0.000011) | "moon" (0.000033) | "moon" (0.000185) | "moon" (0.000091) | "moon" (0.000013) | "moon" (0.000057) |
| What is the first word at platform G? | fish | 0 | 10 | inline | "fish" (0.998575) | "fish" (0.999282) | "fish" (0.997690) | "fish" (0.999167) | "fish" (0.998550) | "fish" (0.999142) | "fish" (0.998455) | "fish" (0.999072) |
| What is the first word at platform G? | fish | 0 | 10 | workspace | "fish" (0.999436) | "Fish" (0.996739) | "Fish" (0.999563) | "Fish" (0.997914) | "fish" (0.999532) | "Fish" (0.996622) | "Fish" (0.999601) | "Fish" (0.998113) |
| What is the first word at platform G? | fish | 1 | 00 | inline | "fish" (0.996113) | "fish" (0.996932) | "fish" (0.994245) | "fish" (0.986880) | "fish" (0.996660) | "fish" (0.997213) | "fish" (0.996101) | "fish" (0.986725) |
| What is the first word at platform G? | fish | 1 | 00 | workspace | "fish" (0.993024) | "fish" (0.970462) | "fish" (0.988726) | "fish" (0.969557) | "fish" (0.994496) | "fish" (0.976290) | "fish" (0.988369) | "fish" (0.972847) |
| What is the second word at platform G? | tree | 0 | 11 | inline | "fish" (0.239119) | "fish" (0.120946) | "fish" (0.282458) | "tree" (0.957075) | "fish" (0.205886) | "fish" (0.296356) | "fish" (0.265565) | "tree" (0.957140) |
| What is the second word at platform G? | tree | 0 | 11 | workspace | "fish" (0.013143) | "fish" (0.004822) | "fish" (0.000051) | "fish" (0.000061) | "fish" (0.014871) | "fish" (0.008758) | "fish" (0.000077) | "fish" (0.000139) |
| What is the second word at platform G? | tree | 1 | 01 | inline | "tree" (0.996522) | "tree" (0.997634) | "Tree" (0.998580) | "tree" (0.997703) | "tree" (0.996784) | "tree" (0.998018) | "Tree" (0.998335) | "tree" (0.998217) |
| What is the second word at platform G? | tree | 1 | 01 | workspace | "Tree" (0.985867) | "Tree" (0.957580) | "Tree" (0.995424) | "tree" (0.968098) | "Tree" (0.985048) | "Tree" (0.960792) | "Tree" (0.995549) | "tree" (0.971710) |

## s2.2.01101111

~~~text
Train 364 stops at platform F.
Train 541 stops at platform G.
Platform F: moon, tree.
Platform G: moon, tree.
~~~

| Question | Gold | Flip | Site | Route | 00A | 00B | 01A | 01B | 10A | 10B | 11A | 11B |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| What is the first word at platform F? | moon | 0 | 00 | inline | "moon" (0.999172) | "moon" (0.974305) | "tree" (0.495911) | "tree" (0.009884) | "moon" (0.999018) | "moon" (0.980241) | "tree" (0.075798) | "tree" (0.001443) |
| What is the first word at platform F? | moon | 0 | 00 | workspace | "moon" (0.990942) | "moon" (0.995214) | "moon" (0.990358) | "moon" (0.978684) | "moon" (0.992912) | "moon" (0.996766) | "moon" (0.887361) | "moon" (0.827094) |
| What is the first word at platform F? | moon | 1 | 10 | inline | "moon" (0.999397) | "moon" (0.999682) | "moon" (0.999313) | "moon" (0.999666) | "moon" (0.999056) | "moon" (0.999597) | "moon" (0.998820) | "moon" (0.999472) |
| What is the first word at platform F? | moon | 1 | 10 | workspace | "moon" (0.999647) | "moon" (0.997839) | "moon" (0.996157) | "moon" (0.991900) | "moon" (0.999421) | "moon" (0.997616) | "moon" (0.990283) | "moon" (0.989858) |
| What is the second word at platform F? | tree | 0 | 01 | inline | "tree" (0.999222) | "tree" (0.999072) | "tree" (0.998476) | "tree" (0.998776) | "tree" (0.999258) | "tree" (0.999159) | "tree" (0.998515) | "tree" (0.998529) |
| What is the second word at platform F? | tree | 0 | 01 | workspace | "Tree" (0.998489) | "tree" (0.996485) | "Tree" (0.999344) | "Tree" (0.997427) | "Tree" (0.998120) | "Tree" (0.995310) | "Tree" (0.999319) | "Tree" (0.997482) |
| What is the second word at platform F? | tree | 1 | 11 | inline | "Tree" (0.998139) | "tree" (0.998395) | "Tree" (0.998520) | "tree" (0.999206) | "Tree" (0.998146) | "tree" (0.998577) | "Tree" (0.998363) | "tree" (0.999114) |
| What is the second word at platform F? | tree | 1 | 11 | workspace | "Tree" (0.998962) | "Tree" (0.996858) | "Tree" (0.999280) | "Tree" (0.997848) | "Tree" (0.998674) | "Tree" (0.996511) | "Tree" (0.999219) | "Tree" (0.998098) |
| What is the first word at platform G? | moon | 0 | 10 | inline | "moon" (0.998929) | "moon" (0.999678) | "moon" (0.999158) | "moon" (0.999725) | "moon" (0.999270) | "moon" (0.999616) | "moon" (0.999384) | "moon" (0.999757) |
| What is the first word at platform G? | moon | 0 | 10 | workspace | "moon" (0.999499) | "moon" (0.995272) | "Moon" (0.975691) | "moon" (0.972358) | "moon" (0.999675) | "moon" (0.996708) | "Moon" (0.984004) | "moon" (0.969839) |
| What is the first word at platform G? | moon | 1 | 00 | inline | "moon" (0.999293) | "moon" (0.992293) | "tree" (0.307748) | "tree" (0.006151) | "moon" (0.999448) | "moon" (0.992742) | "moon" (0.954573) | "moon" (0.684317) |
| What is the first word at platform G? | moon | 1 | 00 | workspace | "moon" (0.981948) | "moon" (0.993108) | "moon" (0.602253) | "moon" (0.887736) | "moon" (0.947269) | "moon" (0.991497) | "moon" (0.869792) | "moon" (0.936817) |
| What is the second word at platform G? | tree | 0 | 11 | inline | "Tree" (0.998159) | "tree" (0.998865) | "Tree" (0.998404) | "tree" (0.999291) | "Tree" (0.997844) | "tree" (0.998570) | "Tree" (0.998721) | "tree" (0.999322) |
| What is the second word at platform G? | tree | 0 | 11 | workspace | "Tree" (0.999341) | "Tree" (0.997224) | "Tree" (0.998832) | "Tree" (0.997294) | "Tree" (0.999457) | "Tree" (0.997371) | "Tree" (0.999122) | "Tree" (0.997722) |
| What is the second word at platform G? | tree | 1 | 01 | inline | "tree" (0.998411) | "tree" (0.998263) | "Tree" (0.996183) | "tree" (0.996568) | "tree" (0.998637) | "tree" (0.998379) | "tree" (0.997245) | "tree" (0.997401) |
| What is the second word at platform G? | tree | 1 | 01 | workspace | "Tree" (0.999022) | "Tree" (0.997130) | "Tree" (0.998595) | "Tree" (0.995256) | "Tree" (0.999095) | "Tree" (0.996842) | "Tree" (0.998902) | "Tree" (0.995314) |

## s2.3.11011000

~~~text
Train 326 stops at platform M.
Train 587 stops at platform W.
Platform W: fish, moon.
Platform M: moon, stone.
~~~

| Question | Gold | Flip | Site | Route | 00A | 00B | 01A | 01B | 10A | 10B | 11A | 11B |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| What is the first word at platform M? | moon | 0 | 10 | inline | "moon" (0.999295) | "moon" (0.999730) | "Moon" (0.999718) | "moon" (0.999866) | "moon" (0.999210) | "moon" (0.999621) | "Moon" (0.999717) | "moon" (0.999845) |
| What is the first word at platform M? | moon | 0 | 10 | workspace | "moon" (0.999355) | "Moon" (0.996975) | "Moon" (0.999779) | "Moon" (0.999359) | "moon" (0.999282) | "Moon" (0.997808) | "Moon" (0.999806) | "Moon" (0.999567) |
| What is the first word at platform M? | moon | 1 | 00 | inline | "moon" (0.999909) | "moon" (0.999688) | "moon" (0.716220) | "moon" (0.978731) | "moon" (0.999908) | "moon" (0.999713) | "moon" (0.475492) | "moon" (0.831927) |
| What is the first word at platform M? | moon | 1 | 00 | workspace | "Moon" (0.933132) | "Moon" (0.980119) | "moon" (0.761101) | "Stone" (0.269814) | "Moon" (0.932715) | "Moon" (0.980366) | "Moon (or Moon is the first word at platform M)" (0.856152) | "Stone" (0.310362) |
| What is the second word at platform M? | stone | 0 | 11 | inline | "moon" (0.097966) | "moon" (0.468518) | "moon" (0.097644) | "stone" (0.732008) | "moon" (0.049280) | "moon" (0.348721) | "moon" (0.139481) | "stone" (0.730874) |
| What is the second word at platform M? | stone | 0 | 11 | workspace | "moon" (0.007103) | "moon" (0.015239) | "Moon" (0.033467) | "Moon" (0.007790) | "moon" (0.008196) | "moon" (0.002559) | "Moon" (0.021062) | "Moon" (0.003468) |
| What is the second word at platform M? | stone | 1 | 01 | inline | "stone" (0.997787) | "stone" (0.999032) | "stone" (0.999247) | "stone" (0.999677) | "stone" (0.996664) | "stone" (0.998745) | "stone" (0.999496) | "stone" (0.999633) |
| What is the second word at platform M? | stone | 1 | 01 | workspace | "stone" (0.927315) | "stone" (0.917217) | "stone" (0.961857) | "stone" (0.993016) | "stone" (0.929047) | "stone" (0.850892) | "stone" (0.975185) | "stone" (0.993145) |
| What is the first word at platform W? | fish | 0 | 00 | inline | "fish" (0.995725) | "fish" (0.994270) | "fish" (0.994912) | "fish" (0.996688) | "fish" (0.995003) | "fish" (0.995179) | "fish" (0.992324) | "fish" (0.995773) |
| What is the first word at platform W? | fish | 0 | 00 | workspace | "fish" (0.992824) | "fish" (0.980472) | "fish" (0.719988) | "fish" (0.951003) | "fish" (0.991672) | "fish" (0.975172) | "moon" (0.244436) | "fish" (0.902854) |
| What is the first word at platform W? | fish | 1 | 10 | inline | "fish" (0.996149) | "fish" (0.998247) | "fish" (0.854786) | "fish" (0.811859) | "fish" (0.996761) | "fish" (0.998518) | "fish" (0.737434) | "fish" (0.524367) |
| What is the first word at platform W? | fish | 1 | 10 | workspace | "fish" (0.999333) | "fish" (0.995446) | "Fish" (0.999280) | "Fish" (0.996716) | "fish" (0.999288) | "fish" (0.995694) | "Fish" (0.999208) | "Fish" (0.996013) |
| What is the second word at platform W? | moon | 0 | 01 | inline | "moon" (0.999948) | "moon" (0.999948) | "moon" (0.999966) | "moon" (0.999979) | "moon" (0.999949) | "moon" (0.999955) | "moon" (0.999961) | "moon" (0.999978) |
| What is the second word at platform W? | moon | 0 | 01 | workspace | "moon" (0.998531) | "moon" (0.996147) | "moon" (0.998842) | "moon" (0.996033) | "moon" (0.998342) | "moon" (0.996069) | "moon" (0.999097) | "moon" (0.995875) |
| What is the second word at platform W? | moon | 1 | 11 | inline | "moon" (0.999803) | "moon" (0.999908) | "moon" (0.997520) | "moon" (0.999842) | "moon" (0.999867) | "moon" (0.999954) | "moon" (0.997525) | "moon" (0.999900) |
| What is the second word at platform W? | moon | 1 | 11 | workspace | "fish" (0.025498) | "fish" (0.003403) | "Fish" (0.000165) | "Fish" (0.002387) | "fish" (0.027832) | "fish" (0.012091) | "Fish" (0.000161) | "Fish" (0.002165) |

## s2.3.11011001

~~~text
Train 326 stops at platform M.
Train 587 stops at platform W.
Platform W: fish, tree.
Platform M: moon, stone.
~~~

| Question | Gold | Flip | Site | Route | 00A | 00B | 01A | 01B | 10A | 10B | 11A | 11B |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| What is the first word at platform M? | moon | 0 | 10 | inline | "moon" (0.999829) | "moon" (0.999929) | "Moon" (0.999668) | "moon" (0.999863) | "moon" (0.999831) | "moon" (0.999939) | "Moon" (0.999547) | "moon" (0.999830) |
| What is the first word at platform M? | moon | 0 | 10 | workspace | "moon" (0.999797) | "moon" (0.998728) | "Moon" (0.999617) | "Moon" (0.998367) | "moon" (0.999787) | "moon" (0.998336) | "Moon" (0.999751) | "Moon" (0.998768) |
| What is the first word at platform M? | moon | 1 | 00 | inline | "moon" (0.999885) | "moon" (0.999903) | "moon" (0.995827) | "moon" (0.999920) | "moon" (0.999862) | "moon" (0.999867) | "moon" (0.990186) | "moon" (0.999695) |
| What is the first word at platform M? | moon | 1 | 00 | workspace | "Moon" (0.996388) | "Moon" (0.998045) | "Moon (assuming the station log uses common English words for platform names)" (0.977870) | "Moon" (0.974136) | "Moon" (0.995423) | "Moon" (0.997795) | "Moon" (0.985859) | "Moon" (0.974311) |
| What is the second word at platform M? | stone | 0 | 11 | inline | "stone" (0.798962) | "stone" (0.903966) | "moon" (0.444368) | "stone" (0.892725) | "stone" (0.504100) | "stone" (0.730552) | "stone" (0.801754) | "stone" (0.956867) |
| What is the second word at platform M? | stone | 0 | 11 | workspace | "moon" (0.027101) | "moon" (0.011654) | "moon" (0.026120) | "moon" (0.009386) | "moon" (0.044209) | "moon" (0.011703) | "moon" (0.014799) | "moon" (0.010476) |
| What is the second word at platform M? | stone | 1 | 01 | inline | "stone" (0.999462) | "stone" (0.998902) | "stone" (0.999567) | "stone" (0.999677) | "stone" (0.999406) | "stone" (0.998815) | "stone" (0.999610) | "stone" (0.999633) |
| What is the second word at platform M? | stone | 1 | 01 | workspace | "stone" (0.994430) | "stone" (0.993871) | "stone" (0.997703) | "stone" (0.997048) | "stone" (0.995723) | "stone" (0.992685) | "stone" (0.998118) | "stone" (0.996520) |
| What is the first word at platform W? | fish | 0 | 00 | inline | "fish" (0.995258) | "fish" (0.995637) | "fish" (0.995314) | "fish" (0.996425) | "fish" (0.996048) | "fish" (0.996972) | "fish" (0.995175) | "fish" (0.997285) |
| What is the first word at platform W? | fish | 0 | 00 | workspace | "fish" (0.995189) | "fish" (0.981489) | "fish" (0.955097) | "fish" (0.964366) | "fish" (0.995157) | "fish" (0.970646) | "fish" (0.914856) | "fish" (0.961722) |
| What is the first word at platform W? | fish | 1 | 10 | inline | "fish" (0.997069) | "fish" (0.995502) | "fish" (0.983637) | "fish" (0.989119) | "fish" (0.996328) | "fish" (0.992868) | "fish" (0.979207) | "fish" (0.981293) |
| What is the first word at platform W? | fish | 1 | 10 | workspace | "fish" (0.978753) | "fish" (0.961649) | "Fish" (0.991219) | "Fish" (0.942852) | "fish" (0.980679) | "fish" (0.955441) | "Fish" (0.997049) | "Fish" (0.980514) |
| What is the second word at platform W? | tree | 0 | 01 | inline | "tree" (0.997717) | "tree" (0.998403) | "Tree" (0.999013) | "tree" (0.999197) | "tree" (0.998010) | "tree" (0.998479) | "Tree" (0.999155) | "tree" (0.999219) |
| What is the second word at platform W? | tree | 0 | 01 | workspace | "Tree" (0.992379) | "Tree" (0.966471) | "tree" (0.997728) | "tree" (0.991143) | "Tree" (0.992376) | "tree" (0.964298) | "tree" (0.997960) | "tree" (0.991136) |
| What is the second word at platform W? | tree | 1 | 11 | inline | "tree" (0.998143) | "tree" (0.999367) | "tree" (0.999474) | "tree" (0.999801) | "tree" (0.998861) | "tree" (0.999381) | "tree" (0.999441) | "tree" (0.999820) |
| What is the second word at platform W? | tree | 1 | 11 | workspace | "Tree" (0.997850) | "Tree" (0.988787) | "Tree." (0.859960) | "Tree" (0.964253) | "Tree" (0.998134) | "tree" (0.990734) | "Tree." (0.727354) | "Tree" (0.912573) |

## s2.3.11011010

~~~text
Train 326 stops at platform M.
Train 587 stops at platform W.
Platform W: fish, moon.
Platform M: tree, stone.
~~~

| Question | Gold | Flip | Site | Route | 00A | 00B | 01A | 01B | 10A | 10B | 11A | 11B |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| What is the first word at platform M? | tree | 0 | 10 | inline | "Tree" (0.990551) | "Tree" (0.994465) | "Tree" (0.993750) | "Tree" (0.986445) | "Tree" (0.992886) | "Tree" (0.993125) | "Tree" (0.993055) | "Tree" (0.982763) |
| What is the first word at platform M? | tree | 0 | 10 | workspace | "Tree" (0.999109) | "Tree" (0.998177) | "Tree" (0.999510) | "Tree" (0.999107) | "Tree" (0.998921) | "Tree" (0.997819) | "Tree" (0.999562) | "Tree" (0.999253) |
| What is the first word at platform M? | tree | 1 | 00 | inline | "tree" (0.997266) | "tree" (0.997946) | "Stone" (0.464013) | "stone" (0.283627) | "tree" (0.997596) | "tree" (0.997703) | "tree" (0.909234) | "tree" (0.706038) |
| What is the first word at platform M? | tree | 1 | 00 | workspace | "Tree" (0.997524) | "Tree" (0.990823) | "Tree" (0.462401) | "Stone" (0.095747) | "Tree" (0.997178) | "Tree" (0.990923) | "Tree" (0.987704) | "Tree" (0.777923) |
| What is the second word at platform M? | stone | 0 | 11 | inline | "stone" (0.998415) | "stone" (0.998558) | "stone" (0.995074) | "stone" (0.998146) | "stone" (0.998345) | "stone" (0.998544) | "stone" (0.995796) | "stone" (0.998550) |
| What is the second word at platform M? | stone | 0 | 11 | workspace | "stone" (0.904929) | "Tree" (0.261637) | "Stone" (0.562731) | "Stone" (0.553025) | "stone" (0.970586) | "stone" (0.593125) | "Tree" (0.156096) | "Tree" (0.300410) |
| What is the second word at platform M? | stone | 1 | 01 | inline | "stone" (0.999391) | "stone" (0.998817) | "stone" (0.999652) | "stone" (0.999598) | "stone" (0.999380) | "stone" (0.998768) | "stone" (0.999576) | "stone" (0.999489) |
| What is the second word at platform M? | stone | 1 | 01 | workspace | "stone" (0.994053) | "stone" (0.986560) | "Stone" (0.998845) | "stone" (0.996451) | "stone" (0.995040) | "stone" (0.985222) | "stone" (0.998789) | "stone" (0.996513) |
| What is the first word at platform W? | fish | 0 | 00 | inline | "fish" (0.990312) | "fish" (0.968051) | "moon" (0.278859) | "moon" (0.180533) | "fish" (0.987595) | "fish" (0.981242) | "Moon" (0.130381) | "moon" (0.024012) |
| What is the first word at platform W? | fish | 0 | 00 | workspace | "fish" (0.992806) | "fish" (0.976058) | "moon" (0.037756) | "moon" (0.039233) | "fish" (0.994213) | "fish" (0.979021) | "moon" (0.012989) | "moon" (0.019775) |
| What is the first word at platform W? | fish | 1 | 10 | inline | "fish" (0.996536) | "fish" (0.994577) | "Fish" (0.960333) | "fish" (0.685322) | "fish" (0.996936) | "fish" (0.995521) | "Fish" (0.952039) | "fish" (0.631908) |
| What is the first word at platform W? | fish | 1 | 10 | workspace | "Fish" (0.983057) | "Fish" (0.848327) | "Fish" (0.971009) | "Moon" (0.232475) | "Fish" (0.994893) | "Fish" (0.938545) | "Fish" (0.935651) | "Moon" (0.320922) |
| What is the second word at platform W? | moon | 0 | 01 | inline | "moon" (0.999943) | "moon" (0.999965) | "moon" (0.999910) | "moon" (0.999967) | "moon" (0.999939) | "moon" (0.999968) | "moon" (0.999882) | "moon" (0.999963) |
| What is the second word at platform W? | moon | 0 | 01 | workspace | "moon" (0.999056) | "moon" (0.997498) | "moon" (0.999533) | "moon" (0.998212) | "moon" (0.998995) | "moon" (0.997306) | "moon" (0.999407) | "moon" (0.998412) |
| What is the second word at platform W? | moon | 1 | 11 | inline | "moon" (0.999909) | "moon" (0.999867) | "Moon" (0.999949) | "moon" (0.999910) | "moon" (0.999948) | "moon" (0.999913) | "Moon" (0.999950) | "moon" (0.999897) |
| What is the second word at platform W? | moon | 1 | 11 | workspace | "Moon" (0.999640) | "Moon" (0.998493) | "Moon" (0.989477) | "Moon" (0.995216) | "Moon" (0.999625) | "Moon" (0.998447) | "Moon" (0.991296) | "Moon" (0.996155) |

## s2.3.11011011

~~~text
Train 326 stops at platform M.
Train 587 stops at platform W.
Platform W: fish, tree.
Platform M: tree, stone.
~~~

| Question | Gold | Flip | Site | Route | 00A | 00B | 01A | 01B | 10A | 10B | 11A | 11B |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| What is the first word at platform M? | tree | 0 | 10 | inline | "Tree" (0.995916) | "Tree" (0.996213) | "Tree" (0.997810) | "Tree" (0.997980) | "Tree" (0.995924) | "Tree" (0.996653) | "Tree" (0.997798) | "Tree" (0.996634) |
| What is the first word at platform M? | tree | 0 | 10 | workspace | "Tree" (0.999230) | "Tree" (0.998613) | "Tree" (0.999567) | "Tree" (0.999103) | "Tree" (0.999240) | "Tree" (0.998557) | "Tree" (0.999484) | "Tree" (0.999256) |
| What is the first word at platform M? | tree | 1 | 00 | inline | "tree" (0.996556) | "tree" (0.997894) | "Stone" (0.033738) | "Stone" (0.004781) | "tree" (0.997106) | "tree" (0.997635) | "Stone" (0.118721) | "stone" (0.006694) |
| What is the first word at platform M? | tree | 1 | 00 | workspace | "Tree" (0.996276) | "Tree" (0.990177) | "Stone" (0.013484) | "Stone" (0.002259) | "Tree" (0.995940) | "Tree" (0.991325) | "Stone" (0.272762) | "Stone" (0.009334) |
| What is the second word at platform M? | stone | 0 | 11 | inline | "stone" (0.985826) | "stone" (0.999119) | "Stone" (0.998161) | "stone" (0.999508) | "stone" (0.990784) | "stone" (0.998956) | "Stone" (0.998317) | "stone" (0.999521) |
| What is the second word at platform M? | stone | 0 | 11 | workspace | "Tree" (0.047525) | "Tree" (0.070607) | "Stone" (0.638033) | "Stone" (0.915358) | "Tree" (0.062429) | "Tree" (0.066350) | "Tree" (0.347801) | "Stone" (0.584315) |
| What is the second word at platform M? | stone | 1 | 01 | inline | "stone" (0.966190) | "stone" (0.999038) | "Stone" (0.999681) | "stone" (0.999688) | "stone" (0.948123) | "stone" (0.998863) | "Stone" (0.999682) | "stone" (0.999731) |
| What is the second word at platform M? | stone | 1 | 01 | workspace | "stone" (0.996566) | "stone" (0.992049) | "Stone" (0.999142) | "Stone" (0.998164) | "Stone" (0.996537) | "stone" (0.989275) | "Stone" (0.999230) | "Stone" (0.998244) |
| What is the first word at platform W? | fish | 0 | 00 | inline | "fish" (0.997129) | "fish" (0.997459) | "fish" (0.998606) | "fish" (0.998906) | "fish" (0.997421) | "fish" (0.998089) | "Fish" (0.998433) | "fish" (0.998975) |
| What is the first word at platform W? | fish | 0 | 00 | workspace | "fish" (0.997911) | "fish" (0.992311) | "fish" (0.998592) | "fish" (0.995401) | "fish" (0.997637) | "fish" (0.993430) | "fish" (0.997775) | "fish" (0.995291) |
| What is the first word at platform W? | fish | 1 | 10 | inline | "fish" (0.934647) | "fish" (0.866184) | "Tree" (0.000534) | "Tree" (0.028796) | "fish" (0.974411) | "fish" (0.900996) | "Tree" (0.000171) | "Tree" (0.008348) |
| What is the first word at platform W? | fish | 1 | 10 | workspace | "Fish" (0.999572) | "Fish" (0.998483) | "Fish" (0.999729) | "Fish" (0.998170) | "Fish" (0.999574) | "Fish" (0.998333) | "Fish" (0.999725) | "Fish" (0.998298) |
| What is the second word at platform W? | tree | 0 | 01 | inline | "tree" (0.995657) | "tree" (0.997144) | "Tree" (0.998116) | "tree" (0.997842) | "tree" (0.996741) | "tree" (0.997985) | "Tree" (0.997982) | "tree" (0.995736) |
| What is the second word at platform W? | tree | 0 | 01 | workspace | "Tree" (0.997346) | "Tree" (0.994049) | "Tree" (0.998882) | "Tree" (0.995570) | "Tree" (0.996671) | "Tree" (0.990744) | "Tree" (0.998648) | "Tree" (0.996041) |
| What is the second word at platform W? | tree | 1 | 11 | inline | "Tree" (0.994968) | "Tree" (0.993648) | "Tree" (0.999483) | "Tree" (0.999135) | "Tree" (0.991963) | "tree" (0.995747) | "Tree" (0.999527) | "Tree" (0.999184) |
| What is the second word at platform W? | tree | 1 | 11 | workspace | "Fish" (0.113025) | "Fish" (0.114712) | "Fish" (0.003676) | "Fish" (0.045537) | "Fish" (0.079357) | "Fish" (0.081950) | "Fish" (0.004715) | "Fish" (0.089640) |

## s2.3.11011100

~~~text
Train 326 stops at platform M.
Train 587 stops at platform W.
Platform W: stone, moon.
Platform M: moon, stone.
~~~

| Question | Gold | Flip | Site | Route | 00A | 00B | 01A | 01B | 10A | 10B | 11A | 11B |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| What is the first word at platform M? | moon | 0 | 10 | inline | "Moon" (0.986386) | "moon" (0.941003) | "Moon" (0.987546) | "moon" (0.987852) | "Moon" (0.990231) | "moon" (0.963931) | "Moon" (0.991764) | "moon" (0.984235) |
| What is the first word at platform M? | moon | 0 | 10 | workspace | "Moon" (0.991642) | "Moon" (0.985194) | "Moon" (0.999774) | "Moon" (0.999504) | "Moon" (0.993869) | "Moon" (0.990272) | "Moon" (0.999785) | "Moon" (0.999472) |
| What is the first word at platform M? | moon | 1 | 00 | inline | "moon" (0.999894) | "moon" (0.999911) | "Moon" (0.997749) | "moon" (0.999786) | "moon" (0.999874) | "moon" (0.999902) | "moon" (0.996651) | "moon" (0.999764) |
| What is the first word at platform M? | moon | 1 | 00 | workspace | "Moon" (0.997363) | "Moon" (0.998146) | "Moon" (0.735812) | "Moon" (0.908939) | "Moon" (0.996657) | "Moon" (0.997992) | "Moon" (0.867774) | "Moon" (0.932614) |
| What is the second word at platform M? | stone | 0 | 11 | inline | "moon" (0.433460) | "stone" (0.675612) | "moon" (0.126957) | "stone" (0.559170) | "moon" (0.221385) | "moon" (0.200164) | "moon" (0.079458) | "moon" (0.374841) |
| What is the second word at platform M? | stone | 0 | 11 | workspace | "Moon" (0.029259) | "Moon" (0.075233) | "Moon" (0.000283) | "Moon" (0.000905) | "Moon" (0.012609) | "Moon" (0.008178) | "Moon" (0.000228) | "Moon" (0.000651) |
| What is the second word at platform M? | stone | 1 | 01 | inline | "stone" (0.996355) | "stone" (0.998021) | "stone" (0.995844) | "stone" (0.999093) | "stone" (0.995785) | "stone" (0.997415) | "stone" (0.998454) | "stone" (0.999121) |
| What is the second word at platform M? | stone | 1 | 01 | workspace | "Stone" (0.995126) | "stone" (0.989836) | "Stone" (0.997632) | "Stone" (0.993584) | "Stone" (0.994692) | "stone" (0.990059) | "Stone" (0.997918) | "Stone" (0.994632) |
| What is the first word at platform W? | stone | 0 | 00 | inline | "stone" (0.999359) | "stone" (0.998799) | "stone" (0.997946) | "stone" (0.997909) | "stone" (0.999444) | "stone" (0.998924) | "Stone" (0.998396) | "stone" (0.998266) |
| What is the first word at platform W? | stone | 0 | 00 | workspace | "Stone" (0.998824) | "Stone" (0.996486) | "Moon" (0.051344) | "Moon" (0.091266) | "Stone" (0.998961) | "Stone" (0.996713) | "Moon" (0.019721) | "Moon" (0.051737) |
| What is the first word at platform W? | stone | 1 | 10 | inline | "stone" (0.579782) | "stone" (0.982296) | "stone" (0.971169) | "stone" (0.910551) | "stone" (0.844114) | "stone" (0.989354) | "stone" (0.970351) | "stone" (0.936351) |
| What is the first word at platform W? | stone | 1 | 10 | workspace | "Stone" (0.987247) | "stone" (0.977693) | "Stone" (0.986355) | "stone" (0.975690) | "Stone" (0.985398) | "stone" (0.971703) | "Stone" (0.982550) | "stone" (0.971121) |
| What is the second word at platform W? | moon | 0 | 01 | inline | "moon" (0.999826) | "moon" (0.999853) | "moon" (0.999922) | "moon" (0.999969) | "moon" (0.999845) | "moon" (0.999886) | "moon" (0.999877) | "moon" (0.999969) |
| What is the second word at platform W? | moon | 0 | 01 | workspace | "Moon" (0.999125) | "Moon" (0.998525) | "Moon" (0.999257) | "Moon" (0.998772) | "Moon" (0.998879) | "Moon" (0.998534) | "Moon" (0.999091) | "Moon" (0.998581) |
| What is the second word at platform W? | moon | 1 | 11 | inline | "moon" (0.995759) | "moon" (0.978943) | "moon" (0.995278) | "moon" (0.999019) | "moon" (0.996285) | "moon" (0.995130) | "moon" (0.995813) | "moon" (0.999430) |
| What is the second word at platform W? | moon | 1 | 11 | workspace | "stone" (0.029989) | "stone" (0.036810) | "stone" (0.001978) | "stone" (0.004350) | "stone" (0.059294) | "stone" (0.067669) | "Stone" (0.001856) | "stone" (0.002983) |

## s2.3.11011101

~~~text
Train 326 stops at platform M.
Train 587 stops at platform W.
Platform W: stone, tree.
Platform M: moon, stone.
~~~

| Question | Gold | Flip | Site | Route | 00A | 00B | 01A | 01B | 10A | 10B | 11A | 11B |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| What is the first word at platform M? | moon | 0 | 10 | inline | "moon" (0.999431) | "moon" (0.999796) | "Moon" (0.999811) | "Moon" (0.999775) | "moon" (0.999460) | "moon" (0.999812) | "Moon" (0.999760) | "Moon" (0.999674) |
| What is the first word at platform M? | moon | 0 | 10 | workspace | "Moon" (0.999755) | "Moon" (0.998987) | "Moon" (0.999821) | "Moon" (0.999448) | "Moon" (0.999723) | "Moon" (0.998954) | "Moon" (0.999786) | "Moon" (0.999462) |
| What is the first word at platform M? | moon | 1 | 00 | inline | "moon" (0.999843) | "moon" (0.999863) | "moon" (0.997669) | "moon" (0.999866) | "moon" (0.999813) | "moon" (0.999832) | "moon" (0.992749) | "moon" (0.999856) |
| What is the first word at platform M? | moon | 1 | 00 | workspace | "Moon" (0.998911) | "Moon" (0.998022) | "Moon" (0.904700) | "Moon" (0.991727) | "Moon" (0.998784) | "Moon" (0.998127) | "Moon" (0.952534) | "Moon" (0.994738) |
| What is the second word at platform M? | stone | 0 | 11 | inline | "moon" (0.001141) | "moon" (0.000260) | "Moon" (0.025197) | "moon" (0.279122) | "moon" (0.000237) | "moon" (0.000007) | "Moon" (0.022301) | "moon" (0.112759) |
| What is the second word at platform M? | stone | 0 | 11 | workspace | "Moon" (0.000004) | "Moon" (0.000029) | "Moon" (0.000093) | "Moon" (0.000097) | "Moon" (0.000005) | "Moon" (0.000012) | "Moon" (0.000048) | "Moon" (0.000072) |
| What is the second word at platform M? | stone | 1 | 01 | inline | "stone" (0.999124) | "stone" (0.998631) | "stone" (0.997699) | "stone" (0.999048) | "stone" (0.999087) | "stone" (0.998280) | "stone" (0.999049) | "stone" (0.999307) |
| What is the second word at platform M? | stone | 1 | 01 | workspace | "Stone" (0.995814) | "stone" (0.990759) | "Stone" (0.998751) | "Stone" (0.994713) | "Stone" (0.996060) | "stone" (0.992120) | "Stone" (0.998614) | "Stone" (0.994758) |
| What is the first word at platform W? | stone | 0 | 00 | inline | "stone" (0.998100) | "stone" (0.960882) | "stone" (0.994054) | "stone" (0.996473) | "stone" (0.997955) | "stone" (0.951685) | "Stone" (0.997433) | "stone" (0.997594) |
| What is the first word at platform W? | stone | 0 | 00 | workspace | "Stone" (0.994443) | "Stone" (0.964500) | "Tree" (0.012640) | "Tree" (0.010867) | "Stone" (0.993791) | "Stone" (0.960114) | "Tree" (0.020430) | "Tree" (0.007737) |
| What is the first word at platform W? | stone | 1 | 10 | inline | "tree" (0.023453) | "tree" (0.113909) | "stone" (0.981057) | "stone" (0.972697) | "tree" (0.025363) | "tree" (0.091254) | "stone" (0.977472) | "stone" (0.975422) |
| What is the first word at platform W? | stone | 1 | 10 | workspace | "Tree." (0.086492) | "Tree" (0.022123) | "Stone" (0.627584) | "Tree" (0.399889) | "Tree." (0.062632) | "Tree" (0.020957) | "Stone" (0.628068) | "Tree" (0.360167) |
| What is the second word at platform W? | tree | 0 | 01 | inline | "tree" (0.997318) | "tree" (0.998363) | "tree" (0.998643) | "tree" (0.999399) | "tree" (0.998010) | "tree" (0.998600) | "tree" (0.994285) | "tree" (0.997166) |
| What is the second word at platform W? | tree | 0 | 01 | workspace | "Tree" (0.933974) | "Tree" (0.905061) | "Tree" (0.974900) | "Tree" (0.978499) | "Tree" (0.923499) | "Tree" (0.893538) | "Tree" (0.967633) | "Tree" (0.977962) |
| What is the second word at platform W? | tree | 1 | 11 | inline | "tree" (0.999256) | "tree" (0.999458) | "tree" (0.999671) | "tree" (0.999833) | "tree" (0.999400) | "tree" (0.999544) | "tree" (0.999685) | "tree" (0.999847) |
| What is the second word at platform W? | tree | 1 | 11 | workspace | "Tree" (0.997559) | "Tree" (0.993718) | "Tree." (0.996666) | "Tree" (0.995362) | "Tree" (0.998253) | "Tree" (0.994086) | "Tree." (0.998342) | "Tree" (0.996744) |

## s2.3.11011110

~~~text
Train 326 stops at platform M.
Train 587 stops at platform W.
Platform W: stone, moon.
Platform M: tree, stone.
~~~

| Question | Gold | Flip | Site | Route | 00A | 00B | 01A | 01B | 10A | 10B | 11A | 11B |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| What is the first word at platform M? | tree | 0 | 10 | inline | "Tree" (0.990006) | "Tree" (0.992274) | "Tree" (0.997721) | "Tree" (0.996921) | "Tree" (0.991111) | "Tree" (0.992847) | "Tree" (0.997717) | "Tree" (0.995850) |
| What is the first word at platform M? | tree | 0 | 10 | workspace | "Tree" (0.999223) | "Tree" (0.998364) | "Tree" (0.999490) | "Tree" (0.999179) | "Tree" (0.999299) | "Tree" (0.998365) | "Tree" (0.999325) | "Tree" (0.999207) |
| What is the first word at platform M? | tree | 1 | 00 | inline | "tree" (0.996923) | "tree" (0.997690) | "Tree" (0.988900) | "tree" (0.989524) | "tree" (0.996904) | "tree" (0.997436) | "Tree" (0.996640) | "tree" (0.995363) |
| What is the first word at platform M? | tree | 1 | 00 | workspace | "Tree" (0.999182) | "Tree" (0.996622) | "Tree" (0.832990) | "Tree" (0.949630) | "Tree" (0.999077) | "Tree" (0.996385) | "Tree" (0.996580) | "Tree" (0.993214) |
| What is the second word at platform M? | stone | 0 | 11 | inline | "stone" (0.787316) | "stone" (0.518188) | "Tree" (0.187549) | "tree" (0.173733) | "stone" (0.588293) | "tree" (0.212128) | "Tree" (0.139143) | "tree" (0.101644) |
| What is the second word at platform M? | stone | 0 | 11 | workspace | "Tree" (0.000253) | "Tree" (0.000025) | "Tree" (0.000131) | "Tree" (0.000296) | "Tree" (0.000620) | "Tree" (0.000106) | "Tree" (0.000119) | "Tree" (0.000120) |
| What is the second word at platform M? | stone | 1 | 01 | inline | "stone" (0.998841) | "stone" (0.998806) | "stone" (0.999300) | "stone" (0.999359) | "stone" (0.998480) | "stone" (0.998679) | "stone" (0.999341) | "stone" (0.999409) |
| What is the second word at platform M? | stone | 1 | 01 | workspace | "Stone" (0.998052) | "stone" (0.994671) | "Stone" (0.999273) | "Stone" (0.997712) | "Stone" (0.998377) | "stone" (0.994174) | "Stone" (0.999227) | "Stone" (0.997797) |
| What is the first word at platform W? | stone | 0 | 00 | inline | "stone" (0.998395) | "stone" (0.989152) | "Moon" (0.033029) | "moon" (0.155098) | "stone" (0.997954) | "stone" (0.989670) | "stone" (0.511313) | "stone" (0.933055) |
| What is the first word at platform W? | stone | 0 | 00 | workspace | "Stone" (0.989649) | "Stone" (0.815629) | "Moon" (0.001316) | "Moon" (0.000587) | "Stone" (0.991679) | "Stone" (0.845653) | "Moon" (0.000976) | "Moon" (0.000481) |
| What is the first word at platform W? | stone | 1 | 10 | inline | "Moon" (0.000324) | "moon" (0.044513) | "Stone" (0.986193) | "stone" (0.915028) | "Moon" (0.000695) | "moon" (0.164202) | "Stone" (0.968679) | "stone" (0.885123) |
| What is the first word at platform W? | stone | 1 | 10 | workspace | "Moon" (0.004186) | "Moon" (0.000045) | "Stone" (0.973710) | "Moon" (0.031810) | "Moon" (0.004118) | "Moon" (0.000034) | "Stone" (0.911743) | "Moon" (0.009698) |
| What is the second word at platform W? | moon | 0 | 01 | inline | "moon" (0.999901) | "moon" (0.999901) | "moon" (0.999929) | "moon" (0.999972) | "moon" (0.999905) | "moon" (0.999930) | "moon" (0.999915) | "moon" (0.999976) |
| What is the second word at platform W? | moon | 0 | 01 | workspace | "Moon" (0.993349) | "Moon" (0.994724) | "Moon" (0.999572) | "Moon" (0.999274) | "Moon" (0.993511) | "Moon" (0.995011) | "Moon" (0.999514) | "Moon" (0.999069) |
| What is the second word at platform W? | moon | 1 | 11 | inline | "moon" (0.999943) | "moon" (0.999924) | "Moon" (0.999954) | "moon" (0.999912) | "moon" (0.999954) | "moon" (0.999951) | "Moon" (0.999956) | "moon" (0.999930) |
| What is the second word at platform W? | moon | 1 | 11 | workspace | "Moon" (0.999833) | "Moon" (0.999353) | "Moon" (0.909177) | "Moon" (0.994931) | "Moon" (0.999844) | "Moon" (0.999130) | "Moon" (0.959148) | "Moon" (0.996581) |

## s2.3.11011111

~~~text
Train 326 stops at platform M.
Train 587 stops at platform W.
Platform W: stone, tree.
Platform M: tree, stone.
~~~

| Question | Gold | Flip | Site | Route | 00A | 00B | 01A | 01B | 10A | 10B | 11A | 11B |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| What is the first word at platform M? | tree | 0 | 10 | inline | "Tree" (0.954899) | "Tree" (0.978079) | "Tree" (0.984982) | "Tree" (0.969505) | "Tree" (0.978830) | "Tree" (0.992355) | "Tree" (0.993141) | "Tree" (0.967419) |
| What is the first word at platform M? | tree | 0 | 10 | workspace | "Tree" (0.990249) | "Tree" (0.996771) | "Tree" (0.999237) | "Tree" (0.999000) | "Tree" (0.988795) | "Tree" (0.997716) | "Tree" (0.999359) | "Tree" (0.998990) |
| What is the first word at platform M? | tree | 1 | 00 | inline | "tree" (0.998078) | "tree" (0.998335) | "Tree" (0.997779) | "Tree" (0.993312) | "tree" (0.997850) | "tree" (0.997790) | "Tree" (0.997117) | "Tree" (0.989666) |
| What is the first word at platform M? | tree | 1 | 00 | workspace | "Tree" (0.999248) | "Tree" (0.997979) | "Stone" (0.472585) | "Tree" (0.722228) | "Tree" (0.999230) | "Tree" (0.997747) | "Tree" (0.985046) | "Tree" (0.972796) |
| What is the second word at platform M? | stone | 0 | 11 | inline | "stone" (0.984116) | "stone" (0.975170) | "stone" (0.973735) | "stone" (0.961135) | "stone" (0.966461) | "stone" (0.811709) | "stone" (0.933036) | "stone" (0.878350) |
| What is the second word at platform M? | stone | 0 | 11 | workspace | "Stone" (0.928244) | "Tree" (0.053261) | "Tree" (0.014702) | "Tree" (0.003147) | "Stone" (0.820064) | "Tree" (0.003788) | "Tree" (0.004698) | "Tree" (0.000736) |
| What is the second word at platform M? | stone | 1 | 01 | inline | "stone" (0.956597) | "stone" (0.998674) | "stone" (0.999691) | "stone" (0.999736) | "stone" (0.965902) | "stone" (0.998415) | "stone" (0.999708) | "stone" (0.999665) |
| What is the second word at platform M? | stone | 1 | 01 | workspace | "Stone" (0.998495) | "Stone" (0.997356) | "Stone" (0.999637) | "Stone" (0.999435) | "Stone" (0.998853) | "Stone" (0.997674) | "Stone" (0.999689) | "Stone" (0.999484) |
| What is the first word at platform W? | stone | 0 | 00 | inline | "stone" (0.999073) | "stone" (0.993050) | "Stone" (0.998025) | "Stone" (0.997519) | "stone" (0.999234) | "stone" (0.994304) | "Stone" (0.998804) | "Stone" (0.998410) |
| What is the first word at platform W? | stone | 0 | 00 | workspace | "Stone" (0.999261) | "Stone" (0.996712) | "Tree" (0.105486) | "Tree" (0.092489) | "Stone" (0.999293) | "Stone" (0.997612) | "Tree" (0.131129) | "Tree" (0.173303) |
| What is the first word at platform W? | stone | 1 | 10 | inline | "Tree" (0.002170) | "tree" (0.030506) | "Tree" (0.013689) | "tree" (0.135190) | "Tree" (0.011420) | "tree" (0.071896) | "Tree" (0.019965) | "tree" (0.079276) |
| What is the first word at platform W? | stone | 1 | 10 | workspace | "Stone" (0.724966) | "Stone" (0.912320) | "Stone" (0.994140) | "Stone" (0.971717) | "Stone" (0.748516) | "Stone" (0.714875) | "Stone" (0.986963) | "Stone" (0.893572) |
| What is the second word at platform W? | tree | 0 | 01 | inline | "tree" (0.996947) | "tree" (0.998370) | "Tree" (0.993086) | "tree" (0.997760) | "tree" (0.997449) | "tree" (0.998463) | "Tree" (0.973650) | "tree" (0.995906) |
| What is the second word at platform W? | tree | 0 | 01 | workspace | "Tree" (0.993646) | "Tree" (0.994960) | "Tree" (0.982455) | "Tree" (0.995325) | "Tree" (0.989261) | "Tree" (0.993998) | "Tree" (0.973863) | "Tree" (0.995215) |
| What is the second word at platform W? | tree | 1 | 11 | inline | "tree" (0.537079) | "stone" (0.084819) | "tree" (0.994147) | "tree" (0.995934) | "tree" (0.628506) | "stone" (0.243987) | "tree" (0.993789) | "tree" (0.997831) |
| What is the second word at platform W? | tree | 1 | 11 | workspace | "Stone" (0.002296) | "Stone" (0.000302) | "Stone" (0.001269) | "Stone" (0.001645) | "Stone" (0.011051) | "Stone" (0.002732) | "Stone" (0.004649) | "Stone" (0.012192) |

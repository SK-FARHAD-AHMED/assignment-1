# Packaging and description: Operation Unthinkable

Video for The Untaken Map. Script: [`untaken-map-operation-unthinkable.md`](untaken-map-operation-unthinkable.md).

## Title and thumbnail (/yt-package)

```
TITLE:     Why Churchill Never Attacked Stalin in 1945
THUMBNAIL: OPERATION UNTHINKABLE
ALT TITLE: Churchill's 1945 Plan to Attack Stalin
```

Linter scores (`title.py`):

| Title | Characters | Score | Issue |
|---|---|---|---|
| Churchill's 1945 Plan to Attack Stalin | 38 | 100 | None. |
| Why Churchill Never Attacked Stalin in 1945 | 43 | 94 | Mobile cuts "in 1945"; the subject survives. |
| In 1945, Churchill Planned to Attack Stalin. Why He Didn't. | 59 | 94 | Mobile cut loses "Stalin". |

The recommended pairing (title 2 with "OPERATION UNTHINKABLE") scores 98. Title 2 was chosen over the 100 because it matches the channel's "Why X Never…" series format and is the question the script answers. "ATTACK STALIN?" as thumbnail text dropped to 80 because it repeats "Stalin".

### Thumbnail brief

- **Expression:** Churchill, unsmiling and stern, from a 1945 photo. No cigar-and-grin shot.
- **Framing:** Churchill's head and shoulders on the left third, looking right. On the right, a buff-coloured file folder with a red "TOP SECRET" stamp, partly open.
- **Text:** "OPERATION" small, "UNTHINKABLE" large underneath, bold condensed font, white with a dark outline, across the folder rather than his face.
- **Background:** dark, desaturated map of 1945 Europe, the Soviet zone in a deep red darker than the stamp, so the white text and stamp stay readable at feed size.
- **Rights:** public-domain or properly licensed photos only. Check the licence on any image used.

## Description (/yt-seo)

```
In May 1945, weeks after Germany surrendered, Winston Churchill ordered a secret plan to attack the Soviet Union: Operation Unthinkable.
Why did Britain and the Allies never go to war with Stalin after World War 2? This documentary opens the file Britain kept classified until 1998.

CHAPTERS
[Run /yt-chapters on the final transcript after recording. Timestamps aren't added here because they'd be made up.]

In this video:
• Why Churchill never trusted Stalin, from the 1919 intervention in Russia to the Nazi–Soviet Pact
• Poland: the country Britain went to war for, and lost to Moscow anyway
• The "iron curtain" telegram, and the order behind Operation Unthinkable
• The plan: a surprise offensive set for 1 July 1945, and the idea of rearming German soldiers
• Why Britain's own planners and Field Marshal Alan Brooke judged it impossible
• America's war with Japan, the Hopkins mission to Moscow, and the atomic bomb
• Unthinkable in reverse: Britain's plan to survive a Soviet advance
• What if it had happened? The third world war that began on the untaken map

This is a documentary about the war that almost followed the Second World War: the plan, the people who rejected it, and why it stayed secret for more than fifty years.

Sources: [add the National Archives file reference and the books you used]

THE UNTAKEN MAP
The territories, decisions and ambitions history left behind.

#OperationUnthinkable #Churchill #WW2History
```

### Tags

```
operation unthinkable, churchill stalin 1945, churchill plan to attack soviet union, operation unthinkable 1945, churchill vs stalin, alan brooke, iron curtain telegram, ww2 aftermath, world war 3 1945, cold war origins, allies vs soviet union, poland 1945, yalta, potsdam conference, the untaken map
```

### Target searches

| Search | In the title | In the first two description lines |
|---|---|---|
| operation unthinkable | no | yes |
| churchill plan to attack soviet union 1945 | Churchill, 1945 | yes |
| why didn't the allies fight stalin after ww2 | Why, Stalin | yes |

"Operation Unthinkable" is not in the title. If search traffic is low after a few weeks, consider adding it.

## Draft chapter titles (/yt-chapters)

No timestamps yet. Run `/yt-chapters` on the recording's `.srt` or `.vtt` to place them. YouTube only shows chapters if the first is 00:00, there are at least three, and each is at least 10 seconds.

1. The file Britain buried
2. Why Churchill never trusted Stalin
3. Poland: the question nobody solved
4. May 1945: the iron curtain
5. Churchill gives the order
6. The plan: attack on 1 July
7. The arithmetic of a new war
8. "Fantastic", Brooke's verdict
9. America's war with Japan
10. Unthinkable in reverse
11. The ballot box and the bomb
12. What if it had happened?
13. The Cold War that followed

Thirteen is a lot for 25 minutes. Once timed, merge any chapter under about a minute into its neighbour (likely 8 into 7, and 10 into 9).

## Before publishing

- Fill in the Sources line.
- Replace the chapters placeholder with the output of `/yt-chapters` on the final transcript.
- Check the facts listed in the script's pull request (#2) against sources.

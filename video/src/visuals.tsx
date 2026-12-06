import React from "react";
import { Compare, DateCard, Dossier, Flash, Headline, NameCard, Percentages, QuoteCard, Scene, TitleCard, TypedPage } from "./components/Cards";
import { LonLat, MapProps, MapScene } from "./components/MapScene";
import type { ArchiveSpec } from "./components/Archive";

// Places
const P: Record<string, LonLat> = {
  london: [-0.13, 51.5],
  moscow: [37.6, 55.75],
  berlin: [13.4, 52.5],
  warsaw: [21.0, 52.23],
  dresden: [13.74, 51.05],
  archangel: [40.5, 64.5],
  murmansk: [33.1, 68.97],
  iceland: [-21.9, 64.1],
  trieste: [13.77, 45.65],
  minsk: [27.56, 53.9],
  tokyo: [139.7, 35.7],
  okinawa: [127.7, 26.3],
  manchuria: [125.5, 45.5],
  frankfurt: [8.7, 50.1],
  hamburg: [10.0, 53.55],
};

const SOV = ["Russia", "Ukraine", "Belarus", "Lithuania", "Latvia", "Estonia", "Moldova"];
const BLOC = [...SOV, "Poland", "Czechia", "Slovakia", "Hungary", "Romania", "Bulgaria"];
const BLOC_SOFT = ["Austria"];
const WEST = ["United Kingdom", "France", "Belgium", "Netherlands", "Luxembourg", "Denmark", "Norway", "Italy"];
const ODER_NEISSE: LonLat[] = [[14.2, 53.9], [14.4, 53.3], [14.6, 52.6], [14.7, 52.0], [14.9, 51.5], [14.95, 51.0], [14.8, 50.85]];

const map1945 = (extra: Partial<MapProps> = {}): MapProps => ({
  view: "europe",
  red: BLOC,
  redSoft: BLOC_SOFT,
  sovietZone: true,
  note: "Borders approximate",
  ...extra,
});

export type Visual = React.ReactElement;

export const VISUALS: Record<number, Visual> = {
  0: <Dossier highlight={undefined} caption="London · May 1945" />,
  1: <Dossier highlight="Dated 22 May 1945" />,
  2: <Scene date="FEBRUARY 1945" place="Yalta" lines={["Churchill · Roosevelt · Stalin"]} />,
  3: <MapScene {...map1945({ redFadeIn: 8, labels: [{ text: "Berlin", at: P.berlin }, { text: "Moscow", at: P.moscow }, { text: "London", at: P.london }] })} />,
  4: <TitleCard kicker="THE UNTAKEN MAP" title="Operation Unthinkable" subtitle="Why Churchill never attacked Stalin" />,
  5: <MapScene view="wide" red={["Russia"]} redFadeIn={20} arrows={[{ from: [0, 58], to: P.archangel, color: "blue", bend: -0.1 }]} labels={[{ text: "Archangel", at: P.archangel }]} caption="Archangel, 1919" />,
  6: <Scene date="1917 – 1922" place="The Bolsheviks win" lines={["Churchill spends the next twenty years warning about them"]} />,
  7: <Scene date="AUGUST 1939" place="The Nazi–Soviet Pact" lines={["Molotov · Ribbentrop"]} />,
  8: (
    <MapScene
      view="poland"
      polandSplit
      redFadeIn={60}
      arrows={[
        { from: [12.5, 52.5], to: [18.5, 52.3], color: "blue", delay: 10 },
        { from: [27, 52], to: [23.6, 52.2], color: "red", delay: 50, bend: -0.1 },
      ]}
      labels={[{ text: "1 September", at: [15.5, 54.2] }, { text: "17 September", at: [26.5, 53.8] }, { text: "Warsaw", at: P.warsaw }]}
      note="Partition line approximate"
    />
  ),
  9: <MapScene view="east" red={["Russia", "Belarus", "Ukraine"]} redSoft={["Estonia", "Latvia", "Lithuania"]} pulse={["Finland"]} labels={[{ text: "Finland · Nov 1939", at: [26, 63] }, { text: "Baltic states · 1940", at: [25, 57.3] }]} />,
  10: <DateCard date="22 JUNE 1941" sub="Germany invades the Soviet Union" />,
  11: <QuoteCard quote="If Hitler invaded hell, I would make at least a favourable reference to the devil in the House of Commons." who="Churchill" source="as recorded by his private secretary" />,
  12: <QuoteCard quote="Britain did not trust Stalin. It needed him." who="The alliance, 1941" hi="needed" />,
  13: (
    <MapScene
      view="wide"
      red={["Russia"]}
      blue={["United Kingdom", "Iceland"]}
      arrows={[
        { from: P.iceland, to: P.murmansk, color: "blue", bend: -0.15 },
        { from: P.iceland, to: P.archangel, color: "blue", bend: -0.25, delay: 30 },
      ]}
      labels={[{ text: "Murmansk", at: P.murmansk }, { text: "Archangel", at: [42, 63.4] }, { text: "PQ 17 · July 1942", at: [8, 72], size: 34 }]}
    />
  ),
  14: <Scene place="1941 – 1945" lines={["Moscow · Stalingrad · Kursk", "Most of the land war against Germany is fought in the East"]} />,
  15: <DateCard date="APRIL 1943" sub="Katyn forest" />,
  16: <DateCard date="KATYN" sub="The USSR denied responsibility until 1990." />,
  17: <MapScene view="poland" red={["Belarus", "Ukraine", "Lithuania"]} lines={[{ points: ODER_NEISSE, delay: 20 }]} labels={[{ text: "Poland moves west", at: [19, 55.6], size: 38 }]} caption="Tehran · late 1943" note="Postwar borders shown" />,
  18: <Scene date="AUGUST 1944" place="Warsaw rises" lines={["The Polish Home Army against the Germans"]} />,
  19: <MapScene view="poland" red={["Belarus", "Ukraine"]} arrows={[{ from: [26, 52.4], to: [21.6, 52.3], color: "red" }]} labels={[{ text: "Warsaw", at: [20.6, 52.6], size: 36 }, { text: "Vistula", at: [20.2, 51.5], size: 26 }]} pulse={["Poland"]} note="Positions approximate" />,
  20: <Percentages />,
  21: <Scene place="Two Polish governments" lines={["London · recognised by Britain", "The Soviet-backed Provisional Government · recognised by Moscow, January 1945"]} />,
  22: <Scene date="FEBRUARY 1945" place="Yalta" lines={["“Free and unfettered elections”"]} />,
  23: <Scene date="FEBRUARY 1945" place="House of Commons" lines={["Churchill defends the Yalta agreement"]} />,
  24: <QuoteCard quote="He may have believed it. He may have needed Parliament to believe it." who="Within weeks, it didn't last" />,
  25: <Headline paper="THE EVENING PRESS" date="12 April 1945" headline="ROOSEVELT DEAD" sub="Truman sworn in as President" />,
  26: <Scene date="MARCH – JUNE 1945" place="The Sixteen" lines={["Polish underground leaders, arrested and tried in Moscow"]} />,
  27: <DateCard date="8 MAY 1945" sub="Victory in Europe" />,
  28: <MapScene {...map1945({ redFadeIn: 6, pulse: ["Poland"], labels: [{ text: "Poland", at: [19.4, 52.1] }] })} />,
  29: <TypedPage heading="TELEGRAM · PRIME MINISTER TO PRESIDENT TRUMAN · 12 MAY 1945" body={"An iron curtain is drawn down upon their front.\nWe do not know what is going on behind."} highlight="iron curtain" caption="Paraphrased from the telegram" />,
  30: <MapScene {...map1945({ view: "east", labels: [{ text: "Western armies hold beyond the agreed lines", at: [11.5, 49.0], size: 28 }], arrows: [{ from: P.frankfurt, to: [12.3, 51.3], color: "blue" }] })} />,
  31: <MapScene view="adriatic" redSoft={["Slovenia", "Croatia"]} blue={["Italy"]} labels={[{ text: "Trieste", at: [13.77, 45.9], size: 40 }]} pulse={["Slovenia"]} caption="May 1945" />,
  32: <MapScene view="adriatic" redSoft={["Slovenia", "Croatia"]} blue={["Italy"]} lines={[{ points: [[13.62, 46.45], [13.6, 46.1], [13.68, 45.85], [13.85, 45.6], [13.7, 45.45]] }]} labels={[{ text: "Trieste", at: [13.77, 45.9], size: 40 }]} caption="June 1945" note="Line approximate" />,
  33: <Scene place="Whitehall" lines={["The Joint Planning Staff"]} />,
  34: <TypedPage heading="OPERATION UNTHINKABLE · REPORT BY THE JOINT PLANNING STAFF · 22 MAY 1945" body={"Object: to impose upon Russia the will of the United States and British Empire.\n\nA square deal for Poland."} highlight="the will of the United States and British Empire" />,
  35: <Dossier caption="Two weeks after victory" />,
  36: <MapScene {...map1945({ arrows: [{ from: [9.5, 51.5], to: [17.5, 52.0], color: "blue" }, { from: [10, 50.2], to: [16.5, 50.4], color: "blue", delay: 24 }], labels: [{ text: "1 July 1945", at: [6, 56.5], size: 44 }] })} />,
  37: <TypedPage heading="OPERATION UNTHINKABLE · ASSUMPTIONS" body={"Surprise.\nFull support of British and American public opinion.\nUse of German manpower?"} highlight="Use of German manpower?" caption="Paraphrased" />,
  38: <Scene place="May 1945" lines={["Surrendered German soldiers"]} />,
  39: <Scene date="WOODFORD · 1954" place="“Keep the weapons”" lines={["Churchill on his 1945 orders to Montgomery"]} />,
  40: <Compare left="Allied forces in Europe" right="Soviet forces in Europe" leftShare={0.45} />,
  41: <DateCard date="BERLIN" sub="April – May 1945" />,
  42: <MapScene view="belarus" red={["Russia", "Ukraine"]} pulse={["Belarus"]} arrows={[{ from: [31, 55.2], to: [26.2, 53.6], color: "red" }, { from: [30.5, 52.0], to: [26.9, 53.3], color: "red", delay: 24, bend: -0.2 }]} labels={[{ text: "Minsk", at: [27.56, 54.3] }]} caption="Operation Bagration · June 1944" />,
  43: <Scene place="Britain runs out of men" lines={["By late 1944, divisions are broken up to keep others at strength"]} />,
  44: <Scene place="Home" lines={["After six years, Britain expects its soldiers back"]} />,
  45: <Scene place="Lend-Lease" lines={["American-built trucks carried the Red Army west"]} />,
  46: <MapScene view="europe" blue={WEST} red={BLOC} sovietZone note="Borders approximate" labels={[{ text: "Sea · Air · Industry", at: [-4, 45.5], size: 34 }]} />,
  47: <MapScene {...map1945({ view: "wide", stamp: "TOTAL WAR" })} />,
  48: <NameCard name="Field Marshal Alan Brooke" role="Chief of the Imperial General Staff" />,
  49: <Scene place="The war diaries" lines={["Written every evening, never meant for the public at the time"]} />,
  50: <QuoteCard quote="The idea is of course fantastic and the chances of success quite impossible." who="Alan Brooke" source="diary, 24 May 1945" hi="quite impossible" />,
  51: <QuoteCard quote="From now on, Russia is all-powerful in Europe." who="Alan Brooke" source="diary, 24 May 1945 (paraphrased)" />,
  52: <MapScene {...map1945({ pulse: BLOC })} />,
  53: <Dossier caption="Unless America wanted it" />,
  54: <MapScene view="pacific" pulse={["Japan"]} red={["Russia"]} labels={[{ text: "Japan", at: [138.5, 37.5], size: 40 }]} />,
  55: <MapScene view="pacific" pulse={["Japan"]} labels={[{ text: "Okinawa · April – June 1945", at: [127.7, 24.6], size: 34 }]} arrows={[{ from: [140, 20], to: [128.2, 26.2], color: "blue" }]} />,
  56: <TypedPage heading="YALTA · AGREEMENT ON THE FAR EAST · FEBRUARY 1945" body={"Two or three months after Germany has surrendered,\nthe Soviet Union shall enter into the war against Japan."} highlight="the Soviet Union shall enter into the war against Japan" caption="Paraphrased" />,
  57: <NameCard name="Harry S. Truman" role="President of the United States" year="April 1945" />,
  58: <NameCard name="Harry Hopkins" role="Envoy to Moscow" year="Late May 1945" />,
  59: <Scene place="Same weeks. Opposite plans." lines={["Washington talks to Stalin", "The sixteen Polish leaders await trial in Moscow"]} />,
  60: <MapScene view="wide" red={BLOC} blue={["United Kingdom", "France"]} arrows={[{ from: [9, 50], to: [-8, 40], color: "blue", bend: 0.2 }]} labels={[{ text: "To the Pacific", at: [-6, 38], size: 34 }]} note="Borders approximate" />,
  61: <Dossier second sub="A second study" />,
  62: <MapScene view="uk" blue={["United Kingdom"]} red={["Netherlands", "Belgium", "Denmark", "Germany", "France"]} redFadeIn={10} arrows={[{ from: [7, 52.5], to: [1.5, 52.5], color: "red" }]} note="Hypothetical" />,
  63: <Dossier second title="UNTHINKABLE" sub="From a plan to attack to a plan to survive" />,
  64: <DateCard date="1949" sub="NATO" />,
  65: <DateCard date="5 JULY 1945" sub="Britain votes" />,
  66: <Scene date="JULY 1945" place="Potsdam" lines={["Churchill · Truman · Stalin"]} />,
  67: <Flash />,
  68: <Headline paper="THE EVENING PRESS" date="26 July 1945" headline="LABOUR WINS" sub="Attlee to be Prime Minister" />,
  69: <MapScene view="poland" lines={[{ points: ODER_NEISSE, delay: 10 }]} pulse={["Poland"]} labels={[{ text: "Oder", at: [13.4, 53.0], size: 30 }, { text: "Neisse", at: [14.3, 51.3], size: 30 }]} />,
  70: <Dossier stamp="TOP SECRET" caption="Into the archive" />,
  71: <MapScene {...map1945({ caption: "What if?", arrows: [{ from: [9.5, 51.5], to: [16.5, 52.0], color: "blue" }] })} />,
  72: <MapScene {...map1945({ view: "east", note: "Hypothetical", arrows: [{ from: [12, 52], to: [18.5, 52.2], color: "blue" }, { from: [24, 55.5], to: [17, 54.2], color: "red", delay: 30, bend: 0.25 }, { from: [24, 48.8], to: [17, 50.3], color: "red", delay: 40, bend: -0.25 }] })} />,
  73: <MapScene {...map1945({ view: "wide", note: "Hypothetical", arrows: [{ from: [14, 52], to: [30, 54], color: "blue" }] })} />,
  74: <MapScene view="pacific" red={["Russia"]} labels={[{ text: "✕  Manchuria", at: P.manchuria, size: 40, color: "#d23a2e" }]} note="Hypothetical" />,
  75: <Flash />,
  76: <MapScene {...map1945()} />,
  77: <Scene date="MARCH 1946" place="Fulton, Missouri" lines={["“From Stettin in the Baltic to Trieste in the Adriatic…”"]} />,
  78: <Scene place="1948 · 1949 · 1949" lines={["Berlin blockade", "NATO", "The Soviet atomic bomb"]} />,
  79: <MapScene {...map1945({ lines: [{ points: [[13.9, 54.2], [11.0, 53.9], [10.6, 52.0], [10.0, 50.6], [12.2, 50.2], [13.6, 48.6], [16.9, 48.6], [16.5, 46.7], [13.7, 45.6]] }] })} />,
  80: <DateCard date="1989" sub="Poland votes" />,
  81: <Scene date="1998" place="The National Archives" lines={["The planning files are opened"]} />,
  82: <Scene place="Did Moscow know?" lines={["The file itself can't tell us"]} />,
  83: <Dossier stamp2="RELEASED 1998" />,
  84: <MapScene {...map1945({ lines: [{ points: [[13.9, 54.2], [11.0, 53.9], [10.6, 52.0], [10.0, 50.6], [12.2, 50.2], [13.6, 48.6], [16.9, 48.6], [16.5, 46.7], [13.7, 45.6]], delay: 30 }] })} />,
  85: <Scene place="Next" lines={["Stalin Wanted Half of Japan in 1945.", "Why Truman Said No."]} />,
  86: <TitleCard title="THE UNTAKEN MAP" subtitle="The territories, decisions and ambitions history left behind." />,
};

// Archive photos and film (public domain, via Wikimedia Commons). `until` < 1 hands over to the beat's graphic.
export const ARCHIVE: Record<number, ArchiveSpec> = {
  0: { key: "veday_crowd", caption: "London, VE Day, 8 May 1945", until: 0.5 },
  2: { key: "yalta", caption: "Yalta, February 1945", pan: "out" },
  5: { key: "archangel", caption: "British troops in North Russia, 1919", until: 0.6, pan: "in" },
  7: { key: "pact_page", caption: "The Nazi–Soviet Pact, August 1939", pan: "in" },
  8: { key: "poland39", caption: "German troops tear down the Polish border barrier, September 1939", until: 0.45, pan: "in" },
  9: { key: "finland", caption: "The Winter War, Finland, 1940", until: 0.55, pan: "right" },
  10: { key: "barbarossa", caption: "Operation Barbarossa, 1941", until: 0.55, pan: "in" },
  13: { key: "pq17", caption: "Convoy PQ 17, Hvalfjord, Iceland, 1942", until: 0.5, pan: "right" },
  14: { key: "stalingrad", caption: "Red Army snipers, Stalingrad", pan: "in" },
  15: { key: "katyn", caption: "Katyn, 1943", until: 0.6 },
  17: { key: "tehran", caption: "Tehran, 1943", until: 0.5, pan: "out" },
  18: { key: "warsaw", caption: "Warsaw Uprising, August 1944", pan: "left" },
  22: { key: "yalta2", caption: "Yalta, February 1945", pan: "in" },
  27: { key: "balcony", caption: "Churchill with the Royal Family, Buckingham Palace, VE Day", start: 52 },
  33: { key: "chiefs", caption: "Churchill and his Chiefs of Staff, 10 Downing Street, 7 May 1945", pan: "in" },
  41: { key: "berlin_flight", caption: "Berlin, 1945" },
  44: { key: "veday_crowd2", caption: "London, 8 May 1945", pan: "right" },
  48: { key: "brooke", caption: "Alan Brooke, 1942", until: 0.5, pan: "in" },
  55: { key: "okinawa", caption: "Over Okinawa, 1945", pan: "left" },
  65: { key: "election", caption: "Churchill campaigning, 1945", pan: "in" },
  66: { key: "potsdam", caption: "Potsdam, 17 July 1945", pan: "out" },
  67: { key: "trinity", caption: "Trinity test, New Mexico, 16 July 1945", until: 0.55 },
  68: { key: "attlee", caption: "Clement Attlee", until: 0.5, pan: "in" },
  75: { key: "trinity", caption: "Trinity test, 16 July 1945", start: 4 },
  77: { key: "fulton", caption: "Truman and Churchill on the way to Fulton, March 1946", until: 0.6, pan: "in" },
  78: { key: "airlift", caption: "The Berlin Airlift, 1948–49", start: 60 },
};

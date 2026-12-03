import React from "react";
import { Composition } from "remotion";
import { SelfTest } from "./selftest/SelfTest";
import { UsChinaBomb, DURATION as UCB_DUR } from "./videos/us-china-bomb/Video";
// VIDEO-REGISTRY: Claude adds one <Composition> per video below (id = slug in PascalCase, duration from timeline.json).
export const Root: React.FC = () => <>
  <Composition id="SelfTest" component={SelfTest} width={1920} height={1080} fps={30} durationInFrames={120} />
  <Composition id="UsChinaBomb" component={UsChinaBomb} width={1920} height={1080} fps={30} durationInFrames={Math.ceil(UCB_DUR * 30)} />
</>;

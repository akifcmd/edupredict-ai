import React from "react";
import { Composition } from "remotion";
import { EduPredictDemo } from "./EduPredictDemo";

export const RemotionRoot: React.FC = () => {
  return (
    <Composition
      id="EduPredictDemo"
      component={EduPredictDemo}
      durationInFrames={3600}
      fps={30}
      width={1920}
      height={1080}
    />
  );
};

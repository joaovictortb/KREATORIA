import React from 'react';
import {Composition} from 'remotion';
import {Natal, FPS, scenes, totalFrames} from './Natal';
import {Natal3D, totalFrames3D} from './Natal3D';

export const Root: React.FC = () => {
  void scenes;
  return (
    <>
      <Composition id="Natal" component={Natal} durationInFrames={totalFrames} fps={FPS} width={1080} height={1920} />
      <Composition id="Natal3D" component={Natal3D} durationInFrames={totalFrames3D} fps={FPS} width={1080} height={1920} />
    </>
  );
};

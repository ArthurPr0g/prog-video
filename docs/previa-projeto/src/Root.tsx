import React from 'react';
import {Composition} from 'remotion';
import {Previa, FPS, DUR, W, H} from './Previa';
export const Root: React.FC = () => (
  <Composition id="Previa" component={Previa} durationInFrames={DUR} fps={FPS} width={W} height={H} />
);

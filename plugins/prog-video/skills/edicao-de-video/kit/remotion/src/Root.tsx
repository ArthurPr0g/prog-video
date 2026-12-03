import React from 'react';
import {Composition} from 'remotion';
import montagem from '../../../planning/montagem.json';
import {Reels} from './Reels';

export const Root: React.FC = () => (
  <Composition
    id="Reels"
    component={Reels}
    durationInFrames={montagem.durFrames}
    fps={montagem.fps}
    width={montagem.largura}
    height={montagem.altura}
  />
);

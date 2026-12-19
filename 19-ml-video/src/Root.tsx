import React from 'react';
import {Composition} from 'remotion';
import {CHECK_FRAMES, DURATION, Video} from './Video';
import {FPS, HEIGHT, WIDTH} from './theme';

export const Root: React.FC = () => (
  <Composition id="ML" component={Video} durationInFrames={DURATION} fps={FPS} width={WIDTH} height={HEIGHT} defaultProps={{checkFrames: CHECK_FRAMES}} />
);

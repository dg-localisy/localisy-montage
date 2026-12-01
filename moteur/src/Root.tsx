import React from 'react';
import {Composition} from 'remotion';
import {Video} from './Video';

export const Root: React.FC = () => (
  <Composition
    id="Video"
    component={Video as any}
    width={1080}
    height={1920}
    fps={30}
    durationInFrames={300}
    defaultProps={{} as any}
    calculateMetadata={({props}: any) => ({
      durationInFrames: Math.max(1, Math.round(props.duree * props.fps)),
      fps: props.fps,
      width: props.largeur,
      height: props.hauteur,
    })}
  />
);

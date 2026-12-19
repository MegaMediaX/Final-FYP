import React from 'react';
import {interpolate, spring, useCurrentFrame, useVideoConfig} from 'remotion';

/** 0 -> 1 spring (no bounce), starting `delay` frames into the current Sequence. */
export const useSpring = (delay = 0, durationInFrames = 20) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  return spring({
    frame: frame - delay,
    fps,
    durationInFrames,
    config: {damping: 200},
  });
};

/** Fade + slide-up wrapper. Use for staggered reveals. */
export const Reveal: React.FC<{
  delay?: number;
  children: React.ReactNode;
  style?: React.CSSProperties;
  dy?: number;
}> = ({delay = 0, children, style, dy = 24}) => {
  const p = useSpring(delay);
  return (
    <div style={{opacity: p, transform: `translateY(${(1 - p) * dy}px)`, ...style}}>
      {children}
    </div>
  );
};

/** Counts from 0 to `value`, finishing about 1 s after `delay`. */
export const CountUp: React.FC<{
  value: number;
  decimals?: number;
  suffix?: string;
  prefix?: string;
  delay?: number;
  style?: React.CSSProperties;
}> = ({value, decimals = 0, suffix = '', prefix = '', delay = 0, style}) => {
  const frame = useCurrentFrame();
  const t = interpolate(frame - delay, [0, 30], [0, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });
  const eased = 1 - Math.pow(1 - t, 3);
  return (
    <span style={style}>
      {prefix}
      {(value * eased).toFixed(decimals)}
      {suffix}
    </span>
  );
};

/** Opacity that is 1 only between [from, to) frames of the current Sequence. Fades 6 frames. */
export const useWindow = (from: number, to: number) => {
  const frame = useCurrentFrame();
  return interpolate(frame, [from, from + 6, to - 6, to], [0, 1, 1, 0], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });
};

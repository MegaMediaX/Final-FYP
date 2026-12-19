import React from 'react';
import {AbsoluteFill, Series, interpolate, useCurrentFrame} from 'remotion';
import {Reveal} from './components/anim';
import {C, FONT, sec as frames} from './theme';

/* Numbers: 15-mold-v3/04-reports/ (FINAL-REPORT.md, POC-REPORT.md).
   The 55/15/30 split is from 15-mold-v3/00-protocol/PASS-CRITERIA.md. */

/** One factor on every caption and reveal time, to keep the whole video under three minutes. */
const PACE = 0.76;
const sec = (s: number) => frames(s * PACE);

/** One caption per entry: [seconds before pacing, text]. Scene length = their sum. */
type Caps = [number, string][];
const length = (caps: Caps) => caps.reduce((n, [s]) => n + sec(s), 0);

const Caption: React.FC<{caps: Caps}> = ({caps}) => {
  const frame = useCurrentFrame();
  let end = 0;
  const current = caps.find(([s]) => (end += sec(s)) > frame) ?? caps[caps.length - 1];
  return (
    <div style={{position: 'absolute', left: 80, right: 80, top: 880, height: 116, display: 'flex', alignItems: 'center', justifyContent: 'center'}}>
      <div style={{background: '#000000aa', borderRadius: 14, padding: '12px 30px', fontSize: 37, lineHeight: 1.3, textAlign: 'center'}}>{current[1]}</div>
    </div>
  );
};

const Banner: React.FC = () => (
  <div style={{position: 'absolute', left: 0, right: 0, bottom: 0, height: 66, background: '#3a2a08', borderTop: `3px solid ${C.warn}`, color: C.warn, fontSize: 30, fontWeight: 700, display: 'flex', alignItems: 'center', justifyContent: 'center'}}>
    Honest limits: public datasets only · no real chamber tested · v3 NOT PASSED
  </div>
);

const Scene: React.FC<{title: string; caps: Caps; children: React.ReactNode}> = ({title, caps, children}) => (
  <AbsoluteFill style={{background: C.bg, color: C.text, fontFamily: FONT}}>
    <div style={{position: 'absolute', left: 80, right: 80, top: 56, fontSize: 62, fontWeight: 800}}>{title}</div>
    <div style={{position: 'absolute', left: 80, right: 80, top: 180, height: 680, display: 'flex', flexDirection: 'column', justifyContent: 'center'}}>{children}</div>
    <Caption caps={caps} />
    <Banner />
  </AbsoluteFill>
);

const box = (color: string = C.line): React.CSSProperties => ({background: C.panel, border: `3px solid ${color}`, borderRadius: 20, padding: '24px 30px'});

const Table: React.FC<{head: string[]; rows: [string[], string, number][]; cols: string}> = ({head, rows, cols}) => (
  <div>
    <div style={{display: 'grid', gridTemplateColumns: cols, gap: 16, padding: '0 33px 14px', fontSize: 33, color: C.dim}}>
      {head.map((h) => <div key={h}>{h}</div>)}
    </div>
    {rows.map(([cells, color, at]) => (
      <Reveal key={cells[0]} delay={sec(at)} style={{marginBottom: 20}}>
        <div style={{...box(color), display: 'grid', gridTemplateColumns: cols, gap: 16, alignItems: 'center', fontSize: 44, minHeight: 96}}>
          {cells.map((c, i) => (
            <div key={i} style={i === 0 ? {fontSize: 37, lineHeight: 1.22} : {fontWeight: 700, lineHeight: 1.2, color: i === cells.length - 1 ? color : C.text}}>{c}</div>
          ))}
        </div>
      </Reveal>
    ))}
  </div>
);

/* ---------- scenes ---------- */

const title: Caps = [[7, 'Can a model look at a photo of mushrooms and tell healthy from diseased?']];
const Title = () => (
  <Scene title="Mold and disease detection" caps={title}>
    <Reveal delay={6}><div style={{fontSize: 96, fontWeight: 800, lineHeight: 1.1}}>The machine learning part</div></Reveal>
    <Reveal delay={20}><div style={{fontSize: 46, color: C.accent, marginTop: 30}}>Data · two models · tests · results · limits</div></Reveal>
  </Scene>
);

const data: Caps = [
  [7, 'Everything comes from four public photo sets. None was taken in our chamber.'],
  [8, 'They differ in mushroom type, camera and setting. That difference turns out to matter.'],
];
const DataScene = () => (
  <Scene title="1. The data" caps={data}>
    <div style={{display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 30}}>
      {[
        ['Zenodo', 'White button mushrooms in one controlled cabin: healthy and 4 diseases', C.info],
        ['Mendeley', 'Mushroom bags, another species and camera: healthy and mold', C.violet],
        ['Hugging Face', 'A very small green-mold set, labelled by AI', C.dim],
        ['M18K', 'Time-lapse of growing mushrooms, assumed all healthy', C.accent],
      ].map(([n, d, c], i) => (
        <Reveal key={n} delay={10 + i * 20}>
          <div style={{...box(c), height: 230}}>
            <div style={{fontSize: 56, fontWeight: 800, color: c}}>{n}</div>
            <div style={{fontSize: 38, marginTop: 14, lineHeight: 1.3}}>{d}</div>
          </div>
        </Reveal>
      ))}
    </div>
  </Scene>
);

const split: Caps = [
  [8, 'Each set is cut three ways: learn on one part, tune on the second, test on the third.'],
  [9, 'Related photos stay together, so the test should not be a near-copy. That protection is imperfect.'],
];
const Split = () => (
  <Scene title="2. Splitting the data" caps={split}>
    <div style={{display: 'flex', gap: 10, height: 240}}>
      {[[55, 'Training', 'the model learns', C.info], [15, 'Validation', 'we tune', C.violet], [30, 'Test', 'locked, scored once', C.warn]].map(([w, n, d, c], i) => (
        <Reveal key={n} delay={8 + i * 25} style={{width: `${w}%`}}>
          <div style={{height: 240, borderRadius: 18, background: c as string, color: '#0b120d', display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', textAlign: 'center'}}>
            <div style={{fontSize: 68, fontWeight: 800}}>{w}%</div>
            <div style={{fontSize: 36, fontWeight: 700}}>{n}</div>
            <div style={{fontSize: 27}}>{d}</div>
          </div>
        </Reveal>
      ))}
    </div>
    <Reveal delay={sec(8)} style={{marginTop: 60}}>
      <div style={{...box(), fontSize: 40, lineHeight: 1.4}}>
        <b style={{color: C.accent}}>Cluster</b> = a group of related photos, for example of the same specimen, counted as one case.
      </div>
    </Reveal>
  </Scene>
);

const words: Caps = [
  [8, 'Recall: of the diseased cases, how many did the model catch? Higher is better.'],
  [8, 'False alarm: of the healthy cases, how many did it wrongly flag? Lower is better.'],
];
const Dots: React.FC<{lit: number; color: string; delay: number}> = ({lit, color, delay}) => {
  const frame = useCurrentFrame();
  const shown = Math.floor(interpolate(frame - delay, [0, 45], [0, lit], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'}));
  return (
    <div style={{display: 'grid', gridTemplateColumns: 'repeat(5, 76px)', gap: 22, margin: '30px 0'}}>
      {Array.from({length: 10}, (_, i) => (
        <div key={i} style={{boxSizing: 'border-box', width: 76, height: 76, borderRadius: 40, background: i < shown ? color : 'transparent', border: `4px solid ${i < shown ? color : C.dim}`}} />
      ))}
    </div>
  );
};
const Words = () => (
  <Scene title="3. Two words for the results" caps={words}>
    <div style={{display: 'flex', gap: 40}}>
      {[
        ['Recall', '10 diseased cases', 8, C.accent, '8 caught = recall 80%', 0.3],
        ['False alarm', '10 healthy cases', 2, C.bad, '2 flagged = false alarm 20%', 8],
      ].map(([n, sub, lit, c, out, at]) => (
        <Reveal key={n as string} delay={sec(at as number)} style={{flex: 1}}>
          <div style={{...box(c as string), display: 'flex', flexDirection: 'column', alignItems: 'center', height: 540}}>
            <div style={{fontSize: 62, fontWeight: 800, color: c as string}}>{n}</div>
            <div style={{fontSize: 36, marginTop: 8}}>{sub} (example numbers)</div>
            <Dots lit={lit as number} color={c as string} delay={sec(at as number) + 30} />
            <div style={{fontSize: 44, fontWeight: 700, marginTop: 20}}>{out}</div>
          </div>
        </Reveal>
      ))}
    </div>
  </Scene>
);

const auc: Caps = [
  [9, 'AUC: take one diseased and one healthy case. How often does the diseased one score higher?'],
  [9, 'The threshold is the score that raises the alarm. Set too high, even a fair model misses disease.'],
];
const Auc = () => (
  <Scene title="4. AUC and threshold" caps={auc}>
    <div style={{display: 'flex', justifyContent: 'space-between', gap: 30}}>
      {[['0.5', 'coin flip', C.bad], ['0.8', 'right 8 times in 10', C.warn], ['1.0', 'perfect ranking', C.accent]].map(([v, d, c], i) => (
        <Reveal key={v} delay={12 + i * 25} style={{flex: 1}}>
          <div style={{...box(c), textAlign: 'center'}}>
            <div style={{fontSize: 100, fontWeight: 800, color: c}}>{v}</div>
            <div style={{fontSize: 36}}>AUC: {d}</div>
          </div>
        </Reveal>
      ))}
    </div>
    <Reveal delay={sec(9)} style={{marginTop: 80}}>
      <div style={{position: 'relative', height: 200}}>
        <div style={{position: 'absolute', top: 90, left: 0, right: 0, height: 8, background: C.line}} />
        {[[8, C.accent], [16, C.accent], [23, C.accent], [31, C.accent], [42, C.accent], [50, C.bad], [57, C.bad], [66, C.bad], [83, C.bad], [92, C.bad]].map(([x, c]) => (
          <div key={x} style={{position: 'absolute', left: `${x}%`, top: 73, width: 42, height: 42, borderRadius: 21, background: c as string}} />
        ))}
        <div style={{position: 'absolute', left: '74%', top: 40, height: 110, width: 7, background: C.warn}} />
        <div style={{position: 'absolute', left: '75%', top: 14, fontSize: 34, color: C.warn, fontWeight: 700}}>threshold too high</div>
        <div style={{position: 'absolute', left: 0, top: 160, fontSize: 30, color: C.dim}}>low score · <span style={{color: C.accent}}>green = healthy</span></div>
        <div style={{position: 'absolute', right: 0, top: 160, fontSize: 30, color: C.dim}}><span style={{color: C.bad}}>red = diseased</span> · high score</div>
      </div>
    </Reveal>
  </Scene>
);

const v3how: Caps = [
  [8, 'Model 1, called v3: ordinary supervised learning, from labelled healthy and diseased photos.'],
  [10, 'Eight ready-made models scored almost the same, so the rule chose the smallest.'],
  [6, 'It was then frozen and tested once.'],
];
const V3How = () => (
  <Scene title="5. Model 1: the trained model (v3)" caps={v3how}>
    <div style={{display: 'flex', alignItems: 'stretch', gap: 22}}>
      {[
        ['Learn', 'from labelled photos: healthy or diseased', 0.3],
        ['Compare', '8 ready-made image models, 5-fold cross-validation (AUC all 0.999+)', 8],
        ['Pick', 'the smallest: EfficientNet-B0', 13],
        ['Test', 'frozen, then scored once', 18],
      ].map(([n, d, at], i) => (
        <React.Fragment key={n as string}>
          {i > 0 && <div style={{alignSelf: 'center', fontSize: 50, color: C.dim}}>→</div>}
          <Reveal delay={sec(at as number)} style={{flex: 1}}>
            <div style={{...box(C.info), height: 380, padding: '30px 22px'}}>
              <div style={{fontSize: 52, fontWeight: 800, color: C.info}}>{n}</div>
              <div style={{fontSize: 36, marginTop: 24, lineHeight: 1.35}}>{d}</div>
            </div>
          </Reveal>
        </React.Fragment>
      ))}
    </div>
  </Scene>
);

const v3res: Caps = [
  [8, 'On the controlled cabin photos it was near perfect. That is also a warning sign.'],
  [10, 'On bags it had never learned from, it failed: it flagged nearly everything.'],
  [8, 'Even after training with bag photos, it still missed too much.'],
  [9, 'It also flagged 96% of healthy time-lapse photos. Overall verdict: NOT PASSED.'],
];
const V3Res = () => (
  <Scene title="6. v3 results: NOT PASSED" caps={v3res}>
    <Table
      cols="2.3fr 1fr 1fr 1.2fr 1.2fr"
      head={['Test', 'AUC', 'Recall', 'False alarm', 'Result']}
      rows={[
        [['Cabin (Zenodo), trained without bag photos', '1.000', '100%', '7%', 'met gates'], C.accent, 0.3],
        [['Bags, trained without bag photos', '0.625', '85%', '82%', 'FAIL'], C.bad, 8],
        [['Bags, trained with bag photos', '0.893', '71%', '9%', 'FAIL'], C.bad, 18],
        [['Healthy time-lapse (M18K)', '—', '—', '96% of photos', 'FAIL'], C.bad, 26],
      ]}
    />
  </Scene>
);

const how: Caps = [
  [8, 'Model 2 never sees a diseased photo. It only learns what healthy looks like.'],
  [9, 'A pretrained network cuts each healthy photo into small patches and remembers a sample.'],
  [10, 'On a new photo, the score is how far its most unusual patch is from anything remembered.'],
  [7, 'The threshold comes from other healthy photos of the same set.'],
];
const Patches: React.FC<{odd?: boolean}> = ({odd}) => (
  <div style={{display: 'grid', gridTemplateColumns: 'repeat(6, 56px)', gap: 5}}>
    {Array.from({length: 36}, (_, i) => {
      const bad = odd && [14, 15, 20].includes(i);
      return <div key={i} style={{width: 56, height: 56, borderRadius: 8, background: bad ? C.bad : ['#d9d3c3', '#cfc8b6', '#e3ded0'][(i * 7) % 3]}} />;
    })}
  </div>
);
const How = () => (
  <Scene title="7. Model 2: the healthy-only detector" caps={how}>
    <div style={{display: 'flex', alignItems: 'center', justifyContent: 'space-between'}}>
      {[
        [<Patches />, 'Healthy photos, cut into patches', 0.3],
        [<div style={{...box(C.accent), width: 440, padding: '20px 16px', textAlign: 'center', fontSize: 36, lineHeight: 1.3}}><b style={{color: C.accent}}>Memory of “normal”</b><br />a sample of healthy patches<br /><span style={{fontSize: 26, color: C.dim}}>network: ResNet50, not retrained</span></div>, 'Nothing about disease is stored', 8],
        [<Patches odd />, 'New photo: unusual patches give a high score', 17],
      ].map(([el, label, at], i) => (
        <React.Fragment key={i}>
          {i > 0 && <div style={{fontSize: 70, color: C.dim, marginBottom: 100}}>→</div>}
          <Reveal delay={sec(at as number)}>
            <div style={{display: 'flex', flexDirection: 'column', alignItems: 'center', width: 470}}>
              <div style={{height: 380, display: 'flex', alignItems: 'center'}}>{el as React.ReactNode}</div>
              <div style={{fontSize: 36, textAlign: 'center', marginTop: 20, height: 100, lineHeight: 1.3}}>{label as string}</div>
            </div>
          </Reveal>
        </React.Fragment>
      ))}
    </div>
    <div style={{textAlign: 'center', fontSize: 27, color: C.dim, marginTop: 10}}>Drawing only, not real photos</div>
  </Scene>
);

const res: Caps = [
  [9, 'On the cabin set it passed. Just 20 healthy photos were already enough.'],
  [10, 'On bags it failed, even with healthy bag photos: it caught only 19% of moldy cases.'],
  [10, 'On the time-lapse set it flagged 78% of healthy photos, perhaps reading growth as change.'],
  [9, 'Memory built from the cabin set, used on bags, was no better than a coin flip.'],
];
const Res = () => (
  <Scene title="8. Healthy-only results" caps={res}>
    <Table
      cols="2.3fr 1fr 1fr 1.2fr 1.2fr"
      head={['Test (all healthy photos of that set)', 'AUC', 'Recall', 'False alarm', 'Result']}
      rows={[
        [['Cabin (Zenodo)', '0.999', '99.7%', '4%', 'PASS'], C.accent, 0.3],
        [['Bags (Mendeley)', '0.782', '19%', '5%', 'FAIL'], C.bad, 9],
        [['Healthy time-lapse (M18K), no pass mark', '—', '—', '78% of photos', 'too high'], C.warn, 19],
        [['Control: cabin memory used on bags', '0.43', '0%', '—', 'like a coin flip'], C.warn, 29],
      ]}
    />
    <div style={{fontSize: 30, color: C.dim, textAlign: 'center', marginTop: 6}}>Green-mold set: only 9 test cases, too few to judge.</div>
  </Scene>
);

const lim: Caps = [
  [10, 'What it shows: in one controlled setting, both approaches work very well.'],
  [11, 'What it does not show: that any of this works in a real chamber.'],
  [10, 'The near-perfect cabin scores may partly come from lighting or photo sessions.'],
];
const Limits = () => (
  <Scene title="9. What it does and does not show" caps={lim}>
    <div style={{display: 'flex', gap: 36}}>
      {[
        ['It shows', C.accent, 0.3, ['On one controlled set, both models separate healthy from diseased very well', 'A model from one setting does not carry over to another', 'Model 2 needs no diseased examples, but still failed on bags']],
        ['It does NOT show', C.bad, 10, ['That it works in a real chamber: no chamber photo was used', 'That near-perfect scores mean it detects disease, not lighting or session', 'That it stays valid as light, lens or substrate change', 'A blind test of model 2: it was chosen after seeing v3 results']],
      ].map(([h, c, at, items]) => (
        <Reveal key={h as string} delay={sec(at as number)} style={{flex: 1}}>
          <div style={{...box(c as string), height: 610}}>
            <div style={{fontSize: 52, fontWeight: 800, color: c as string}}>{h}</div>
            {(items as string[]).map((t) => (
              <div key={t} style={{fontSize: 34, lineHeight: 1.3, marginTop: 24, display: 'flex', gap: 16}}><span style={{color: c as string}}>●</span><span>{t}</span></div>
            ))}
          </div>
        </Reveal>
      ))}
    </div>
  </Scene>
);

const SCENES: [Caps, React.FC][] = [
  [title, Title], [data, DataScene], [split, Split], [words, Words], [auc, Auc],
  [v3how, V3How], [v3res, V3Res], [how, How], [res, Res], [lim, Limits],
];
export const DURATION = SCENES.reduce((n, [c]) => n + length(c), 0);
/** Last frame of every caption: the fullest state of the screen, used for layout checks. */
export const CHECK_FRAMES: number[] = [];
let at = 0;
for (const [caps] of SCENES) for (const [s] of caps) CHECK_FRAMES.push((at += sec(s)) - 1);

export const Video: React.FC = () => (
  <Series>
    {SCENES.map(([caps, S], i) => (
      <Series.Sequence key={i} durationInFrames={length(caps)}>
        <S />
      </Series.Sequence>
    ))}
  </Series>
);

/**
 * SeasonArt — a decorative seasonal background scene for the dashboard's
 * month cards. Each month maps to a season; each season combines two
 * layers, both hand-drawn line art in the app's own palette (pale
 * terracotta strokes, teal accents — the same colors the balances and
 * brand already use):
 *
 *   1. a ground scene — one bottom-anchored SVG (meadows, pool water,
 *      snowdrifts, bare trees) that scales with the card
 *   2. floating elements — small fixed-size SVGs (sun, butterfly,
 *      snowflakes, falling leaves) positioned with percentages
 *
 * The split exists because a bottom-anchored cover-fit scene crops
 * from the TOP on wide cards: anything "in the sky" would vanish
 * exactly on the screens where the cards are widest. Floating elements
 * keep their pixel size and percentage position at every card width.
 *
 *   winter — snowflakes drifting over snowdrifts
 *   spring — butterflies over a green meadow of grass, daisies,
 *            tulips
 *   summer — a sun above two calm wave lines with a floating
 *            volleyball
 *   autumn — falling leaves between two bare trees
 *
 * Purely decorative: aria-hidden, pointer-events-none, pale enough to
 * sit under the card's text.
 */

import type { ReactNode } from 'react';

type Season = 'winter' | 'spring' | 'summer' | 'autumn';

function seasonFor(month: number): Season {
  if (month === 12 || month <= 2) return 'winter';
  if (month <= 5) return 'spring';
  if (month <= 8) return 'summer';
  return 'autumn';
}

// ── Floating elements (fixed pixel size, % position) ─────────

/** Wrapper for a floating element: centered viewBox, percent position,
 * pixel size. Small enough to never be cropped. The viewBox is set per
 * element so each drawing fills its box (a butterfly in the sun's
 * viewBox would render a third of its size). */
function Float({
  left,
  top,
  size,
  viewBox = '-28 -28 56 56',
  rotate = 0,
  children,
}: {
  left: string;
  top: string;
  size: number;
  viewBox?: string;
  rotate?: number;
  children: ReactNode;
}) {
  return (
    <svg
      viewBox={viewBox}
      className="absolute"
      style={{ left, top, width: size, height: size }}
      fill="none"
      strokeWidth={2}
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      <g
        transform={rotate ? `rotate(${rotate})` : undefined}
        className="stroke-brand-200 dark:stroke-brand-400"
      >
        {children}
      </g>
    </svg>
  );
}

/** A sun with eight rays, centered on the origin. */
function SunFloat() {
  const rays: ReactNode[] = [];
  for (let i = 0; i < 8; i++) {
    const a = (i * Math.PI) / 4;
    rays.push(
      <line
        key={i}
        x1={17 * Math.cos(a)}
        y1={17 * Math.sin(a)}
        x2={(17 + (i % 2 === 0 ? 7 : 5)) * Math.cos(a)}
        y2={(17 + (i % 2 === 0 ? 7 : 5)) * Math.sin(a)}
      />,
    );
  }
  return (
    <>
      <circle r="12" />
      {rays}
    </>
  );
}

/** A six-arm snowflake centered on the origin. */
function FlakeFloat() {
  const arms: ReactNode[] = [];
  for (let i = 0; i < 3; i++) {
    const a = (i * Math.PI) / 3;
    const dx = 12 * Math.cos(a);
    const dy = 12 * Math.sin(a);
    arms.push(<line key={i} x1={-dx} y1={-dy} x2={dx} y2={dy} />);
  }
  return (
    <>
      {arms}
      <circle
        r="1.5"
        className="fill-brand-200 stroke-none dark:fill-brand-400"
      />
    </>
  );
}

/** A tiny butterfly: two wing pairs, body, antennae — teal so the
 * meadow reads green. */
function ButterflyFloat() {
  return (
    <g className="stroke-teal-300 dark:stroke-teal-400">
      <circle cx="-4" cy="-2" r="4" />
      <circle cx="4" cy="-2" r="4" />
      <circle cx="-2.6" cy="3" r="2.8" />
      <circle cx="2.6" cy="3" r="2.8" />
      <path d="M0 -3 L0 4" />
      <path d="M0 -3 C -1 -5.5 -2.5 -6.5 -4 -7 M0 -3 C 1 -5.5 2.5 -6.5 4 -7" />
    </g>
  );
}

/** A falling leaf: pointed oval with a vein. */
function LeafFloat({ filled }: { filled?: boolean }) {
  return (
    <>
      <path
        d="M0 -7 C 4.5 -4 4.5 4 0 7 C -4.5 4 -4.5 -4 0 -7 Z"
        className={filled ? 'fill-brand-100 dark:fill-brand-700' : undefined}
      />
      <path d="M0 5 L0 -5" strokeWidth={1.6} />
    </>
  );
}

// ── Ground scenes (bottom-anchored, 600×180, slice) ──────────

function SceneFrame({ children }: { children: ReactNode }) {
  return (
    <svg
      viewBox="0 0 600 180"
      preserveAspectRatio="xMidYMax slice"
      fill="none"
      strokeWidth={2}
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
      className="absolute inset-0 h-full w-full stroke-brand-200 dark:stroke-brand-400"
    >
      {children}
    </svg>
  );
}

/** A grass tuft: three blades fanning up from (x, y) — teal like the
 * summer water, so the meadow reads green. */
function Tuft({ x, y, s }: { x: number; y: number; s: number }) {
  return (
    <g
      transform={`translate(${x} ${y}) scale(${s})`}
      className="stroke-teal-300 dark:stroke-teal-400"
    >
      <path d="M0 0 C -1.5 -5 -3.5 -8 -6 -10" />
      <path d="M0 0 C -0.5 -6 0.5 -10 2 -13" />
      <path d="M0 0 C 1.5 -5 3.5 -7 6 -9" />
    </g>
  );
}

/** A small daisy: five petal circles and a teal center. */
function Bloom({ x, y, s }: { x: number; y: number; s: number }) {
  const petals: [number, number][] = [
    [0, -4.5],
    [4.3, -1.4],
    [2.6, 3.6],
    [-2.6, 3.6],
    [-4.3, -1.4],
  ];
  return (
    <g transform={`translate(${x} ${y}) scale(${s})`}>
      {petals.map(([px, py]) => (
        <circle key={`${px}${py}`} cx={px} cy={py} r="3" />
      ))}
      <circle
        r="1.6"
        className="fill-teal-400 stroke-none dark:fill-teal-300"
      />
    </g>
  );
}

/** A tulip: teal stem and leaves, terracotta cup with the classic
 * top notch. */
function Tulip({ x, y, s }: { x: number; y: number; s: number }) {
  return (
    <g transform={`translate(${x} ${y}) scale(${s})`}>
      <path d="M0 0 L0 -21" className="stroke-teal-300 dark:stroke-teal-400" />
      <path d="M-5.5 -21 C -6.5 -12 -3 -7 0 -7 C 3 -7 6.5 -12 5.5 -21 C 2.5 -16.5 -2.5 -16.5 -5.5 -21 Z" />
      <path
        d="M0 -4 C -3 -5 -4.5 -6.5 -5.5 -9 M0 -2.5 C 3 -3.5 4 -5 4.5 -7.5"
        className="stroke-teal-300 dark:stroke-teal-400"
      />
    </g>
  );
}

/** A volleyball: circle with two S seams and a horizontal band. */
function Volleyball({ x, y, s }: { x: number; y: number; s: number }) {
  return (
    <g
      transform={`translate(${x} ${y}) scale(${s})`}
      className="stroke-brand-300 dark:stroke-brand-400"
    >
      <circle r="10" />
      <path d="M-10 1 C -4 3.5 4 3.5 10 1" />
      <path d="M-3.2 -9.5 C -6.5 -4 -6.5 4 -3.2 9.5" />
      <path d="M3.2 -9.5 C 6.5 -4 6.5 4 3.2 9.5" />
    </g>
  );
}

/** A bare (naked) tree: trunk and five branches, base at (0, 0). */
function BareTree({
  x,
  y,
  s,
  o,
}: {
  x: number;
  y: number;
  s: number;
  o?: number;
}) {
  return (
    <g transform={`translate(${x} ${y}) scale(${s})`} opacity={o ?? 1}>
      <path d="M0 0 C 1 -14 0 -26 -2 -40" strokeWidth={3.5} />
      <path d="M-1 -18 C 6 -24 12 -28 19 -31" />
      <path d="M13 -26.5 C 15 -33 14.5 -39 13 -45" />
      <path d="M-1.5 -28 C -8 -33 -12 -38 -14 -45" />
      <path d="M-11.5 -37 C -13.5 -43 -14 -49 -13 -55" />
      <path d="M-2 -38 C 3 -42 6 -47 7 -53" />
      <path d="M-2 -48 C -5 -52 -7 -57 -7.5 -62" />
    </g>
  );
}

/** One smooth repeating wave line spanning the scene. */
function WaveLine({ y, o }: { y: number; o?: number }) {
  let d = `M -20 ${y} Q 5 ${y - 5} 30 ${y}`;
  for (let i = 1; i < 13; i++) d += ` T ${30 + i * 50} ${y}`;
  return (
    <path
      d={d}
      opacity={o ?? 1}
      className="stroke-teal-200 dark:stroke-teal-400"
    />
  );
}

/** A snowman: three balls, stick arms, coal face and buttons, and a
 * carrot nose (the one orange he gets). Base at (0, 0). */
function Snowman({ x, y, s }: { x: number; y: number; s: number }) {
  return (
    <g transform={`translate(${x} ${y}) scale(${s})`}>
      {/* body */}
      <circle cy="-9" r="9" />
      <circle cy="-22" r="6.5" />
      <circle cy="-32" r="4.5" />
      {/* stick arms */}
      <path d="M-7.5 -24 L -14 -29 M -14 -29 L -12 -26.5" />
      <path d="M7.5 -24 L 14 -29 M 14 -29 L 12 -26.5" />
      {/* face */}
      <circle
        cx="-1.6"
        cy="-33"
        r="0.7"
        className="fill-brand-300 stroke-none dark:fill-brand-400"
      />
      <circle
        cx="1.6"
        cy="-33"
        r="0.7"
        className="fill-brand-300 stroke-none dark:fill-brand-400"
      />
      <path
        d="M0.8 -32 L 5.5 -31.2 L 0.8 -30.4 Z"
        className="fill-brand-400 stroke-none dark:fill-brand-500"
      />
      {/* buttons */}
      <circle
        cx="0"
        cy="-24"
        r="0.7"
        className="fill-brand-300 stroke-none dark:fill-brand-400"
      />
      <circle
        cx="0"
        cy="-20"
        r="0.7"
        className="fill-brand-300 stroke-none dark:fill-brand-400"
      />
    </g>
  );
}

// ── The four scenes ──────────────────────────────────────────

/** Winter — snowflakes drifting over snowdrifts and ground snow. */
function WinterScene() {
  return (
    <>
      {/* ground: two overlapping snowdrifts, snowman, settled snow */}
      <SceneFrame>
        <path d="M-10 164 C 60 146 150 144 240 160" />
        <path d="M170 180 C 280 158 420 156 610 170" />
        <Snowman x={405} y={156} s={1.05} />
        <g className="fill-brand-200 stroke-none dark:fill-brand-400">
          <circle cx="104" cy="150" r="2.2" />
          <circle cx="296" cy="128" r="2.4" />
          <circle cx="378" cy="140" r="1.8" />
          <circle cx="452" cy="126" r="2" />
          <circle cx="536" cy="152" r="2.2" />
          <circle cx="184" cy="142" r="1.7" />
          <circle cx="322" cy="158" r="1.6" />
        </g>
      </SceneFrame>
      {/* floating snowflakes */}
      <Float left="6%" top="14%" size={24}>
        <FlakeFloat />
      </Float>
      <Float left="18%" top="8%" size={16}>
        <FlakeFloat />
      </Float>
      <Float left="33%" top="18%" size={28}>
        <FlakeFloat />
      </Float>
      <Float left="47%" top="10%" size={18}>
        <FlakeFloat />
      </Float>
      <Float left="60%" top="20%" size={24}>
        <FlakeFloat />
      </Float>
      <Float left="73%" top="10%" size={15}>
        <FlakeFloat />
      </Float>
      <Float left="84%" top="22%" size={28}>
        <FlakeFloat />
      </Float>
      <Float left="3%" top="42%" size={14}>
        <FlakeFloat />
      </Float>
      <Float left="28%" top="50%" size={13}>
        <FlakeFloat />
      </Float>
      <Float left="68%" top="52%" size={14}>
        <FlakeFloat />
      </Float>
    </>
  );
}

/** Spring — a butterfly above a low meadow of grass and flowers. */
function SpringScene() {
  return (
    <>
      {/* ground: green grass and flowers along the bottom edge */}
      <SceneFrame>
        <Tuft x={54} y={164} s={1.2} />
        <Tuft x={132} y={161} s={0.9} />
        <Tuft x={226} y={166} s={1.25} />
        <Tuft x={330} y={164} s={1} />
        <Tuft x={428} y={161} s={1.2} />
        <Tuft x={520} y={164} s={0.95} />
        <Tuft x={578} y={163} s={1.1} />
        <Bloom x={96} y={154} s={1.15} />
        <Bloom x={272} y={158} s={0.95} />
        <Bloom x={464} y={154} s={1.1} />
        <Tulip x={176} y={159} s={1.15} />
        <Tulip x={388} y={161} s={1} />
        <Tulip x={556} y={160} s={0.9} />
      </SceneFrame>
      {/* floating: butterflies and drifting petals */}
      <Float left="14%" top="32%" size={18} viewBox="-11 -11 22 22">
        <ButterflyFloat />
      </Float>
      <Float left="52%" top="32%" size={14} viewBox="-11 -11 22 22">
        <ButterflyFloat />
      </Float>
      <Float left="72%" top="12%" size={16} viewBox="-11 -11 22 22">
        <ButterflyFloat />
      </Float>
      <Float
        left="30%"
        top="44%"
        size={16}
        viewBox="-10 -10 20 20"
        rotate={-24}
      >
        <LeafFloat filled />
      </Float>
      <Float left="72%" top="54%" size={15} viewBox="-10 -10 20 20" rotate={30}>
        <LeafFloat />
      </Float>
    </>
  );
}

/** Summer — a sun above two calm wave lines; a volleyball floats on
 * the water in terracotta so it reads against the teal. */
function SummerScene() {
  return (
    <>
      {/* ground: the pool — two pale wave lines */}
      <SceneFrame>
        <WaveLine y={140} o={0.8} />
        <WaveLine y={162} o={0.35} />
        <Volleyball x={428} y={134} s={1.1} />
      </SceneFrame>
      {/* floating sky */}
      <Float left="32%" top="10%" size={46}>
        <SunFloat />
      </Float>
    </>
  );
}

/** Autumn — falling leaves between two bare trees. */
function AutumnScene() {
  return (
    <>
      {/* ground: trees and a quiet ground line */}
      <SceneFrame>
        <BareTree x={512} y={178} s={1.3} />
        <BareTree x={52} y={178} s={0.78} o={0.85} />
      </SceneFrame>
      {/* floating falling leaves */}
      <Float left="8%" top="18%" size={21} viewBox="-10 -10 20 20" rotate={-24}>
        <LeafFloat filled />
      </Float>
      <Float left="18%" top="44%" size={18} viewBox="-10 -10 20 20" rotate={38}>
        <LeafFloat />
      </Float>
      <Float left="28%" top="12%" size={22} viewBox="-10 -10 20 20" rotate={12}>
        <LeafFloat />
      </Float>
      <Float
        left="38%"
        top="58%"
        size={19}
        viewBox="-10 -10 20 20"
        rotate={-38}
      >
        <LeafFloat filled />
      </Float>
      <Float left="47%" top="30%" size={16} viewBox="-10 -10 20 20" rotate={18}>
        <LeafFloat />
      </Float>
      <Float left="55%" top="70%" size={14} viewBox="-10 -10 20 20" rotate={52}>
        <LeafFloat />
      </Float>
      <Float
        left="63%"
        top="16%"
        size={21}
        viewBox="-10 -10 20 20"
        rotate={-12}
      >
        <LeafFloat />
      </Float>
      <Float left="72%" top="44%" size={18} viewBox="-10 -10 20 20" rotate={30}>
        <LeafFloat />
      </Float>
      <Float
        left="82%"
        top="60%"
        size={14}
        viewBox="-10 -10 20 20"
        rotate={-20}
      >
        <LeafFloat />
      </Float>
      <Float left="90%" top="26%" size={19} viewBox="-10 -10 20 20" rotate={42}>
        <LeafFloat filled />
      </Float>
      <Float
        left="12%"
        top="68%"
        size={16}
        viewBox="-10 -10 20 20"
        rotate={-50}
      >
        <LeafFloat />
      </Float>
      <Float left="50%" top="80%" size={13} viewBox="-10 -10 20 20" rotate={20}>
        <LeafFloat filled />
      </Float>
      <Float left="86%" top="78%" size={13} viewBox="-10 -10 20 20" rotate={64}>
        <LeafFloat />
      </Float>
    </>
  );
}

const SCENES: Record<Season, () => ReactNode> = {
  winter: WinterScene,
  spring: SpringScene,
  summer: SummerScene,
  autumn: AutumnScene,
};

export function SeasonArt({ month }: { month: number }) {
  const Scene = SCENES[seasonFor(month)];
  return (
    <span
      aria-hidden="true"
      className="scene-art pointer-events-none absolute inset-0 select-none opacity-40 dark:opacity-25"
    >
      <Scene />
    </span>
  );
}

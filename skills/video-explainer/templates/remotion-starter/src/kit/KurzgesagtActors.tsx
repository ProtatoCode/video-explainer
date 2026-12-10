import React from "react";
import { interpolate, useCurrentFrame } from "remotion";

export type ActorMood = "happy" | "curious" | "worried" | "amazed" | "intense";

export interface ExpressiveFaceProps {
  cx?: number;
  cy?: number;
  scale?: number;
  mood?: ActorMood;
  blinkIntervalFrames?: number;
  lookX?: number;
  lookY?: number;
}

export const ExpressiveFace: React.FC<ExpressiveFaceProps> = ({
  cx = 0,
  cy = 0,
  scale = 1,
  mood = "happy",
  blinkIntervalFrames = 96,
  lookX = 0,
  lookY = 0,
}) => {
  const frame = useCurrentFrame();
  const cycle = frame % blinkIntervalFrames;
  const blink =
    cycle >= blinkIntervalFrames - 5
      ? interpolate(
          cycle,
          [blinkIntervalFrames - 5, blinkIntervalFrames - 3, blinkIntervalFrames - 1],
          [1, 0.08, 1],
          { extrapolateLeft: "clamp", extrapolateRight: "clamp" }
        )
      : 1;

  const eyeRadius = mood === "amazed" || mood === "worried" ? 19 : 16;
  const eyeDist = 30;

  return (
    <g transform={`translate(${cx}, ${cy}) scale(${scale})`}>
      {/* Left & Right Eyes */}
      {[-eyeDist, eyeDist].map((ex, idx) => (
        <g key={idx} transform={`translate(${ex}, -4) scale(1, ${blink})`}>
          <circle cx={0} cy={0} r={eyeRadius} fill="#0F172A" />
          <circle
            cx={lookX + 4}
            cy={lookY - 4}
            r={eyeRadius * 0.38}
            fill="#FFFFFF"
          />
          <circle
            cx={lookX - 4}
            cy={lookY + 5}
            r={eyeRadius * 0.16}
            fill="#FFFFFF"
            opacity={0.75}
          />
        </g>
      ))}

      {/* Cheek glow when happy or curious */}
      {(mood === "happy" || mood === "curious") && (
        <>
          <ellipse cx={-44} cy={14} rx={11} ry={6} fill="#FF4D8D" opacity={0.42} />
          <ellipse cx={44} cy={14} rx={11} ry={6} fill="#FF4D8D" opacity={0.42} />
        </>
      )}

      {/* Eyebrows */}
      {mood === "worried" && (
        <>
          <path
            d="M -44 -26 Q -30 -32 -16 -22"
            fill="none"
            stroke="#0F172A"
            strokeWidth={5}
            strokeLinecap="round"
          />
          <path
            d="M 44 -26 Q 30 -32 16 -22"
            fill="none"
            stroke="#0F172A"
            strokeWidth={5}
            strokeLinecap="round"
          />
        </>
      )}
      {mood === "intense" && (
        <>
          <path
            d="M -44 -28 L -14 -20"
            fill="none"
            stroke="#0F172A"
            strokeWidth={5.5}
            strokeLinecap="round"
          />
          <path
            d="M 44 -28 L 14 -20"
            fill="none"
            stroke="#0F172A"
            strokeWidth={5.5}
            strokeLinecap="round"
          />
        </>
      )}

      {/* Mouth */}
      {mood === "happy" && (
        <path
          d="M -16 14 Q 0 30 16 14 Z"
          fill="#0F172A"
        />
      )}
      {mood === "curious" && (
        <ellipse cx={0} cy={20} rx={8} ry={9} fill="#0F172A" />
      )}
      {mood === "worried" && (
        <path
          d="M -16 26 Q 0 14 16 26"
          fill="none"
          stroke="#0F172A"
          strokeWidth={5}
          strokeLinecap="round"
        />
      )}
      {mood === "amazed" && (
        <ellipse cx={0} cy={22} rx={11} ry={13} fill="#0F172A" />
      )}
      {mood === "intense" && (
        <path
          d="M -18 22 Q 0 15 18 22"
          fill="none"
          stroke="#0F172A"
          strokeWidth={5}
          strokeLinecap="round"
        />
      )}
    </g>
  );
};

export interface KurzgesagtAstronautProps {
  x: number;
  y: number;
  scale?: number;
  rotationDeg?: number;
  waveArm?: boolean;
  stretchX?: number;
}

export const KurzgesagtAstronaut: React.FC<KurzgesagtAstronautProps> = ({
  x,
  y,
  scale = 1,
  rotationDeg = 0,
  waveArm = false,
  stretchX = 1,
}) => {
  const frame = useCurrentFrame();
  const bob = Math.sin(frame * 0.08) * 8;
  const armWave = waveArm ? Math.sin(frame * 0.25) * 18 - 25 : 8;
  const jetFlicker = 0.75 + 0.25 * Math.sin(frame * 0.7);

  return (
    <g
      transform={`translate(${x}, ${y + bob}) rotate(${rotationDeg}) scale(${scale * stretchX}, ${scale})`}
    >
      {/* Jetpack + animated plasma puff */}
      <rect x={-34} y={-8} width={22} height={46} rx={10} fill="#475569" />
      <ellipse
        cx={-23}
        cy={48}
        rx={9 * jetFlicker}
        ry={16 * jetFlicker}
        fill="#00E5FF"
        opacity={0.85}
      />

      {/* Torso */}
      <rect x={-22} y={-12} width={44} height={54} rx={20} fill="#F8FAFC" />
      <rect x={-12} y={2} width={24} height={16} rx={6} fill="#38BDF8" />

      {/* Arms */}
      <path
        d="M -20 4 Q -42 18 -34 32"
        fill="none"
        stroke="#E2E8F0"
        strokeWidth={12}
        strokeLinecap="round"
      />
      <g transform={`translate(20, 2) rotate(${armWave})`}>
        <path
          d="M 0 0 Q 20 -12 28 -22"
          fill="none"
          stroke="#F8FAFC"
          strokeWidth={12}
          strokeLinecap="round"
        />
        <circle cx={29} cy={-23} r={7} fill="#FFD166" />
      </g>

      {/* Legs */}
      <path
        d="M -10 38 L -16 64"
        stroke="#E2E8F0"
        strokeWidth={13}
        strokeLinecap="round"
      />
      <path
        d="M 10 38 L 16 64"
        stroke="#F8FAFC"
        strokeWidth={13}
        strokeLinecap="round"
      />

      {/* Oversized cute helmet + reflective visor */}
      <circle cx={0} cy={-36} r={34} fill="#FFFFFF" />
      <rect x={-24} y={-54} width={48} height={36} rx={18} fill="#0F172A" />
      <path
        d="M -16 -46 Q -4 -52 12 -46"
        fill="none"
        stroke="#38BDF8"
        strokeWidth={4}
        strokeLinecap="round"
        opacity={0.75}
      />
      <circle cx={-10} cy={-34} r={4} fill="#38BDF8" />
      <circle cx={10} cy={-34} r={4} fill="#38BDF8" />
    </g>
  );
};

export interface KurzgesagtSpaceshipProps {
  x: number;
  y: number;
  scale?: number;
  angleDeg?: number;
}

export const KurzgesagtSpaceship: React.FC<KurzgesagtSpaceshipProps> = ({
  x,
  y,
  scale = 1,
  angleDeg = 0,
}) => {
  const frame = useCurrentFrame();
  const flame = 0.8 + 0.25 * Math.sin(frame * 0.85);

  return (
    <g transform={`translate(${x}, ${y}) rotate(${angleDeg}) scale(${scale})`}>
      {/* Glowing thruster flame */}
      <path
        d={`M -48 -14 L ${-92 * flame} 0 L -48 14 Z`}
        fill="#00E5FF"
        opacity={0.9}
      />
      <path
        d={`M -48 -7 L ${-74 * flame} 0 L -48 7 Z`}
        fill="#FFFFFF"
      />

      {/* Swept purple rocket wings */}
      <path d="M -38 -14 L -62 -44 L -12 -18 Z" fill="#7C3AED" />
      <path d="M -38 14 L -62 44 L -12 18 Z" fill="#6D28D9" />

      {/* Main hull */}
      <path
        d="M -52 -20 Q 10 -28 66 0 Q 10 28 -52 20 Z"
        fill="#A78BFA"
      />
      <path
        d="M -52 0 Q 10 28 66 0 L -52 0 Z"
        fill="#7C3AED"
        opacity={0.45}
      />

      {/* Glowing cockpit window */}
      <ellipse cx={16} cy={0} rx={15} ry={11} fill="#0F172A" stroke="#38BDF8" strokeWidth={3} />
      <ellipse cx={19} cy={-3} rx={6} ry={3.5} fill="#E0F2FE" opacity={0.7} />
    </g>
  );
};

export interface KurzgesagtBlackHoleProps {
  cx: number;
  cy: number;
  radius?: number;
  spinSpeed?: number;
}

export const KurzgesagtBlackHole: React.FC<KurzgesagtBlackHoleProps> = ({
  cx,
  cy,
  radius = 150,
  spinSpeed = 1,
}) => {
  const frame = useCurrentFrame();
  const rot = frame * 1.4 * spinSpeed;
  const pulse = 1 + 0.025 * Math.sin(frame * 0.14);

  return (
    <g transform={`translate(${cx}, ${cy}) scale(${pulse})`}>
      <defs>
        <radialGradient id="kzBhOuterGlow" cx="50%" cy="50%" r="50%">
          <stop offset="35%" stopColor="#050214" stopOpacity="1" />
          <stop offset="62%" stopColor="#FF4D8D" stopOpacity="0.55" />
          <stop offset="84%" stopColor="#7C3AED" stopOpacity="0.25" />
          <stop offset="100%" stopColor="#0A0620" stopOpacity="0" />
        </radialGradient>
      </defs>

      {/* Outer atmospheric glow */}
      <circle cx={0} cy={0} r={radius * 2.25} fill="url(#kzBhOuterGlow)" />

      {/* Tilted stepped neon accretion disk rings (back half + front warp) */}
      <g transform="rotate(-14)">
        <ellipse
          cx={0}
          cy={0}
          rx={radius * 2.15}
          ry={radius * 0.62}
          fill="none"
          stroke="#7C3AED"
          strokeWidth={radius * 0.24}
          opacity={0.65}
        />
        <ellipse
          cx={0}
          cy={0}
          rx={radius * 1.82}
          ry={radius * 0.50}
          fill="none"
          stroke="#FF4D8D"
          strokeWidth={radius * 0.18}
          opacity={0.85}
        />
        <ellipse
          cx={0}
          cy={0}
          rx={radius * 1.48}
          ry={radius * 0.38}
          fill="none"
          stroke="#FF8800"
          strokeWidth={radius * 0.14}
        />
        {/* Rotating bright plasma streaks on accretion disk */}
        <ellipse
          cx={0}
          cy={0}
          rx={radius * 1.66}
          ry={radius * 0.44}
          fill="none"
          stroke="#FFE066"
          strokeWidth={6}
          strokeDasharray={`${radius * 0.9} ${radius * 1.3}`}
          strokeDashoffset={-rot * 3}
          strokeLinecap="round"
        />
      </g>

      {/* Stepped vertical gravitational lensing halo (classic Kurzgesagt signature!) */}
      <circle cx={0} cy={0} r={radius * 1.26} fill="none" stroke="#FF4D8D" strokeWidth={12} opacity={0.75} />
      <circle cx={0} cy={0} r={radius * 1.13} fill="none" stroke="#FF8800" strokeWidth={10} opacity={0.92} />
      <circle cx={0} cy={0} r={radius * 1.03} fill="none" stroke="#FFE066" strokeWidth={6} />

      {/* Event Horizon Abyss */}
      <circle cx={0} cy={0} r={radius * 0.96} fill="#03010A" />

      {/* Lower front overlapping bright accretion band */}
      <g transform="rotate(-14)">
        <path
          d={`M ${-radius * 1.8} 6 Q 0 ${radius * 0.72} ${radius * 1.8} 6`}
          fill="none"
          stroke="#FF8800"
          strokeWidth={radius * 0.14}
          strokeLinecap="round"
          opacity={0.9}
        />
        <path
          d={`M ${-radius * 1.45} 4 Q 0 ${radius * 0.52} ${radius * 1.45} 4`}
          fill="none"
          stroke="#FFE066"
          strokeWidth={radius * 0.08}
          strokeLinecap="round"
        />
      </g>
    </g>
  );
};

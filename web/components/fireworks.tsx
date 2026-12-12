"use client";

import { useEffect, useRef } from "react";

const COLORS = ["#1f3bff", "#8c9bff", "#ffd200", "#f7971e", "#ffffff", "#ff5f6d", "#38ef7d"];

type Spark = { x: number; y: number; vx: number; vy: number; life: number; max: number; color: string; size: number };

/**
 * BEER5 (#352): fireworks for the "It's a Cheers!" moment. One <canvas>, no dependency, about two seconds of bursts.
 * Nothing moves with prefers-reduced-motion. Decorative: aria-hidden, never takes a click.
 */
export function Fireworks({ bursts = 7 }: { bursts?: number }) {
  const ref = useRef<HTMLCanvasElement>(null);

  useEffect(() => {
    const canvas = ref.current;
    const ctx = canvas?.getContext("2d");
    if (!canvas || !ctx || window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    const fit = () => {
      canvas.width = canvas.clientWidth * dpr;
      canvas.height = canvas.clientHeight * dpr;
    };
    fit();
    const sparks: Spark[] = [];
    const burst = (x: number, y: number) => {
      const n = 70;
      for (let i = 0; i < n; i++) {
        const a = (i / n) * Math.PI * 2 + Math.random() * 0.2;
        const v = (2.2 + Math.random() * 3.2) * dpr;
        sparks.push({ x, y, vx: Math.cos(a) * v, vy: Math.sin(a) * v, life: 0, max: 55 + Math.random() * 35,
                      color: COLORS[(Math.random() * COLORS.length) | 0], size: (1.6 + Math.random() * 1.8) * dpr });
      }
    };
    const timers: number[] = [];
    for (let b = 0; b < bursts; b++) {
      timers.push(window.setTimeout(() => {
        burst(canvas.width * (0.15 + Math.random() * 0.7), canvas.height * (0.12 + Math.random() * 0.4));
      }, b * 260));
    }
    let raf = 0;
    const tick = () => {
      ctx.globalCompositeOperation = "destination-out";
      ctx.fillStyle = "rgba(0,0,0,0.22)";
      ctx.fillRect(0, 0, canvas.width, canvas.height);
      ctx.globalCompositeOperation = "lighter";
      for (let i = sparks.length - 1; i >= 0; i--) {
        const s = sparks[i];
        s.life++;
        s.vx *= 0.985;
        s.vy = s.vy * 0.985 + 0.06 * dpr;
        s.x += s.vx;
        s.y += s.vy;
        const alpha = 1 - s.life / s.max;
        if (alpha <= 0) {
          sparks.splice(i, 1);
          continue;
        }
        ctx.globalAlpha = alpha;
        ctx.fillStyle = s.color;
        ctx.beginPath();
        ctx.arc(s.x, s.y, s.size, 0, Math.PI * 2);
        ctx.fill();
      }
      ctx.globalAlpha = 1;
      raf = requestAnimationFrame(tick);
    };
    raf = requestAnimationFrame(tick);
    window.addEventListener("resize", fit);
    return () => {
      cancelAnimationFrame(raf);
      timers.forEach(clearTimeout);
      window.removeEventListener("resize", fit);
    };
  }, [bursts]);

  return <canvas ref={ref} aria-hidden className="pointer-events-none absolute inset-0 h-full w-full" />;
}

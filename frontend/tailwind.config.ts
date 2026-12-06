import type { Config } from "tailwindcss";

export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        canvas: "#111827",
        layer: "#1F2937",
        ink: "#F9FAFB",
        muted: "#9CA3AF",
        strategy: "#8B5CF6",
        ux: "#06B6D4",
        eng: "#10B981",
        hitl: "#F59E0B",
      },
      fontFamily: {
        sans: ["Inter", "ui-sans-serif", "system-ui", "-apple-system", "Segoe UI", "sans-serif"],
        mono: ["ui-monospace", "SFMono-Regular", "Cascadia Code", "Consolas", "monospace"],
      },
      boxShadow: {
        "glow-violet": "0 0 24px -4px rgba(139, 92, 246, 0.55)",
        "glow-cyan": "0 0 24px -4px rgba(6, 182, 212, 0.5)",
        "glow-emerald": "0 0 24px -4px rgba(16, 185, 129, 0.5)",
        "glow-amber": "0 0 24px -4px rgba(245, 158, 11, 0.45)",
        panel: "0 24px 80px -32px rgba(0, 0, 0, 0.85)",
      },
      keyframes: {
        "pulse-glow": {
          "0%, 100%": { opacity: "1", transform: "scale(1)" },
          "50%": { opacity: "0.45", transform: "scale(0.82)" },
        },
        dash: { to: { strokeDashoffset: "-28" } },
        "fade-up": {
          from: { opacity: "0", transform: "translateY(6px)" },
          to: { opacity: "1", transform: "translateY(0)" },
        },
        "slide-in": {
          from: { opacity: "0", transform: "translateX(18px)" },
          to: { opacity: "1", transform: "translateX(0)" },
        },
      },
      animation: {
        "pulse-glow": "pulse-glow 1.7s ease-in-out infinite",
        dash: "dash 1.1s linear infinite",
        "fade-up": "fade-up 0.25s ease-out both",
        "slide-in": "slide-in 0.22s ease-out both",
      },
    },
  },
  plugins: [],
} satisfies Config;

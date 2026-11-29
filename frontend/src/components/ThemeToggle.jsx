import React from 'react';
import { IconSun, IconMoon } from './Icons';

export default function ThemeToggle({ theme, onToggle }) {
  const isDark = theme === 'dark';
  return (
    <button
      type="button"
      onClick={onToggle}
      aria-label={isDark ? 'Switch to light mode' : 'Switch to dark mode'}
      title={isDark ? 'Switch to light mode' : 'Switch to dark mode'}
      className="inline-flex items-center justify-center w-8 h-8 rounded-lg bg-slate-200/70 hover:bg-slate-200 dark:bg-white/5 dark:hover:bg-white/10 border border-slate-300/80 dark:border-white/10 text-slate-700 dark:text-slate-200 transition"
    >
      {isDark ? <IconSun className="w-4 h-4 text-amber-300" /> : <IconMoon className="w-4 h-4 text-indigo-600" />}
    </button>
  );
}

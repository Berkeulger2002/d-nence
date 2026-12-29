import { useEffect, useState, type CSSProperties } from 'react';

type Props = { mode: 'single' | 'battle' };
const letters = ['D', 'Ö', 'N', 'E', 'N', 'C', 'E'];
const positions = [
  [65, -95, -24], [-80, 90, 18], [120, 65, -20],
  [-100, -80, 26], [75, 110, -16], [-65, 75, 22], [-110, -60, -22],
];

export default function OpeningSplash({ mode }: Props) {
  const [phase, setPhase] = useState<'open' | 'closing' | 'hidden'>('open');

  useEffect(() => {
    const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    const closeTimer = window.setTimeout(() => setPhase('closing'), reducedMotion ? 500 : 2800);
    const hideTimer = window.setTimeout(() => setPhase('hidden'), reducedMotion ? 900 : 3400);
    return () => { window.clearTimeout(closeTimer); window.clearTimeout(hideTimer); };
  }, []);

  if (phase === 'hidden') return null;

  return <div className={`opening-splash${phase === 'closing' ? ' opening-splash--closing' : ''}`}
              role="status" aria-label="Dönence açılıyor">
    <div className="opening-splash__content">
      <img className="opening-splash__symbol" src="/donence-swap-icon.png" alt="" aria-hidden="true" />
      <h1>HARFLER <span>YERİNE DÖNÜYOR</span></h1>
      <div className="opening-splash__letters" aria-label="DÖNENCE">
        {letters.map((letter, index) => {
          const [x, y, angle] = positions[index];
          return <span key={index} className="opening-splash__letter"
                       style={{ '--i': index, '--x': `${x}px`, '--y': `${y}px`,
                         '--angle': `${angle}deg` } as CSSProperties}
                       aria-hidden="true">{letter}</span>;
        })}
      </div>
      <p className="opening-splash__mode">
        {mode === 'battle' ? 'BATTLE' : 'GÜNLÜK KELİME OYUNU'}
      </p>
    </div>
  </div>;
}

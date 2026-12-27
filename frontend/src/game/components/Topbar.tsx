import { closeHost, hostConfigured } from '../../host/bridge.ts';

export default function Topbar({ onOpenHelp }: { onOpenHelp: () => void }) {
  return <header className="bundle-mast">
    <div className="bundle-brand" aria-label="Orbit">
      <span className="bundle-brandmark" aria-hidden="true">◎</span>
      <span><strong>orb<span>i</span>t</strong><small>Günlük kelime oyunu</small></span>
    </div>
    <div className="bundle-mast-actions">
      <span className="bundle-chip"><span aria-hidden="true">●</span> Günlük bulmaca</span>
      <button className="bundle-help-button" type="button" aria-label="Nasıl oynanır?"
        onClick={onOpenHelp}>?</button>
      {hostConfigured && <button className="bundle-help-button" type="button"
        aria-label="Oyunu kapat" onClick={closeHost}>×</button>}
    </div>
  </header>;
}

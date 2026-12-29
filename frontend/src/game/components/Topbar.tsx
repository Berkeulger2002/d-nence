import { closeHost, hostConfigured } from '../../host/bridge.ts';

export default function Topbar({ onOpenHelp }: { onOpenHelp: () => void }) {
  return <header className="bundle-mast">
    <div className="bundle-brand" aria-label="Dönence">
      <img className="bundle-brandmark" src="/donence-swap-icon.png" alt="" aria-hidden="true" />
      <span><strong>dön<span>e</span>nce</strong><small>Günlük kelime oyunu</small></span>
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

import { isDemo } from '../../api.ts';
import Board from '../components/Board.tsx';
import { computeStates } from '../game.ts';
import { printDate } from '../gameFlow.ts';
import type { useGameController } from '../hooks/useGameController.ts';

export default function GameScreen({ game }: { game: ReturnType<typeof useGameController> }) {
  const {
    loading, error, boot, requestedDate, level, progress, todayDate,
    letters, selected, chooseCell, wordWave, swapFlash, returnToday,
    movesLeft, notice, syncError, syncing, syncResult, openStats,
    openArchive, setShowHelp,
  } = game;
  const isArchive = !!level && !!todayDate && level.date !== todayDate;
  const correct = level ? computeStates(level, letters).filter(state => state === 'IN_PLACE').length : 0;
  const total = level?.cells.length ?? 0;
  const battleEnabled = import.meta.env.VITE_ORBIT_BATTLE_ENABLED === 'true';

  return <main className="bundle-layout">
    <aside className="bundle-rail">
      <div className="bundle-eyebrow">Her gün yeni bir yörünge</div>
      <h1>Harfleri<br /><em>yerine</em> koy.</h1>
      <p>İki harfe dokun, yerlerini değiştir ve bulmacanın bütün kelimelerini tamamla. Kısa bir mola, tatlı bir keşif.</p>
      <div className="bundle-rail-card">
        <span className="bundle-tiny">Bugünün rotası</span>
        <strong>{level?.words.length ?? 5} kelime. Tek tahta.</strong>
        <p>Doğru yerindeki harfler sabitlenir. Her takas seni çözüme yaklaştırır.</p>
        <div className="bundle-orbit-art" aria-hidden="true"><span className="bundle-planet" /><span className="bundle-satellite" /><span className="bundle-spark">✦</span></div>
      </div>
    </aside>

    <section className="bundle-phone" aria-label="Orbit oyun arayüzü">
      <div className="bundle-phone-top">
        <div className="bundle-overline"><span>ORBIT / GÜNLÜK OYUN</span>
          <span className="bundle-issue">{level ? (isDemo ? 'ÖRNEK' : printDate(level.date)) : 'GÜNLÜK'}</span></div>
        <div className="bundle-title-row"><div>
          <h2>{isArchive ? 'Arşiv bulmacası' : 'Bugünün bulmacası'}</h2>
          <p>Kelimeleri tamamla, yörüngeyi kur.</p>
        </div><div className="bundle-streak"><strong>✦</strong><small>Günlük</small></div></div>
        <nav className="bundle-tabs" aria-label="Oyun bölümleri">
          <button className="bundle-tab bundle-tab--active" type="button" aria-current="page"
            onClick={isArchive ? returnToday : undefined}>Bugün</button>
          <button className="bundle-tab" type="button" disabled={isDemo}
            onClick={() => void openArchive()}>Arşiv</button>
          <button className="bundle-tab" type="button" onClick={() => void openStats()}>İstatistik</button>
          {battleEnabled ? <a className="bundle-tab" href="/battle">Battle</a>
            : <span className="bundle-tab bundle-tab--soon">Battle <small>○</small></span>}
        </nav>
      </div>

      <div className="bundle-content">
        {loading ? <div className="center-message" role="status"><span className="spinner" />Bulmaca yükleniyor…</div>
          : error ? <div className="center-message" role="alert">
            <span className="message-icon">!</span><h2>Bulmaca yüklenemedi</h2><p>{error}</p>
            <button className="primary-button" type="button" onClick={() => void boot(requestedDate)}>Tekrar dene</button>
          </div>
          : level && progress ? <>
            <div className="bundle-game-heading"><div><strong>Günlük oyun</strong><small>{level.words.length} kelimeyi tamamla</small></div>
              <button className="bundle-text-button" type="button" onClick={() => setShowHelp(true)}>Nasıl oynanır ↗</button></div>
            <div className="bundle-status-bar"><div className="bundle-metric bundle-metric--accent"><span>Kalan hamle</span><strong>{movesLeft}</strong></div>
              <div className="bundle-metric"><span>Doğru harf</span><strong>{correct}/{total}</strong></div></div>
            <div className="bundle-progress" role="progressbar" aria-label="Doğru harf ilerlemesi"
              aria-valuenow={correct} aria-valuemin={0} aria-valuemax={total}>
              <div style={{ width: `${total ? correct / total * 100 : 0}%` }} /></div>
            <div className="bundle-board-wrap"><Board level={level}
              letters={progress.outcome === 'LOST' ? level.solution : letters}
              selected={selected} onCell={progress.outcome || progress.offerPending ? undefined : chooseCell}
              reveal={!!progress.outcome} wave={wordWave} swapped={swapFlash} />
              <p>{progress.outcome ? 'Bölüm tamamlandı.' : 'İki hareketli harfe sırayla dokunarak takas et.'}</p></div>
            <div className="bundle-legend" aria-label="Harf durumları">
              <span><i className="bundle-dot bundle-dot--green" />Doğru yerde</span>
              <span><i className="bundle-dot bundle-dot--yellow" />Kelimenin içinde</span>
              <span><i className="bundle-dot bundle-dot--gray" />Başka yerde</span>
            </div>
            {!progress.outcome ? <div className="bundle-notice" role="status" aria-live="polite">{notice}</div>
              : <div className="bundle-result" role="status">
                <h3>{progress.outcome === 'LOST' ? 'Bu sefer olmadı' : 'Bulmaca tamamlandı! ✦'}</h3>
                <p>{progress.outcome === 'LOST' ? 'Hamleler bitti. Yukarıda çözümü görebilirsin.'
                  : progress.outcome === 'SOLVED_EXTRA' ? `${progress.swaps.length} hamlede ek hakla çözdün · puan 0`
                    : `${progress.swaps.length} hamlede çözdün · ${movesLeft} hamle kaldı`}</p>
                <small>En kısa çözüm: {level.par} hamle</small>
                {!isDemo && <p className={syncError ? 'sync-note sync-note--error' : 'sync-note'}>
                  {syncing ? 'Sonuç gönderiliyor…' : syncError || (progress.synced
                    ? progress.verified === false ? 'Sonuç doğrulanamadı; istatistiklere eklenmedi.' : 'Sonuç kaydedildi.'
                    : 'Sonuç gönderilmeyi bekliyor.')}</p>}
              </div>}
            <div className="bundle-action-row">
              {isArchive && <button className="secondary-button" type="button" onClick={returnToday}>← Bugüne dön</button>}
              {!isDemo && progress.outcome && !progress.synced && <button className="secondary-button" type="button"
                disabled={syncing} onClick={() => void syncResult(level, progress)}>Sonucu tekrar gönder</button>}
              <button className="primary-button" type="button" onClick={() => void openStats()}>İstatistikler →</button>
            </div>
            {isDemo && <p className="bundle-demo-note">Örnek tahta gösteriliyor. Gerçek günlük bölüm için backend bağlantısını aç.</p>}
          </> : null}
      </div>
      <footer className="bundle-bottom"><span>ORBIT · GÜNLÜK OYUN</span><b>Her harf yerini bulur ✦</b></footer>
    </section>
  </main>;
}

import HowToPlay from './HowToPlay.tsx';
import Archive from './Archive.tsx';
import { useGameController } from './hooks/useGameController.ts';
import GameScreen from './screens/GameScreen.tsx';
import Topbar from './components/Topbar.tsx';
import RewardModal from './components/RewardModal.tsx';
import StatsScreen from './screens/StatsScreen.tsx';

export default function App() {
  const game = useGameController();
  const {
    level, progress, selected, setSelected,
    showHelp, setShowHelp, showStats, setShowStats, showArchive,
    archiveSession, archiveError, closeArchive, summary,
    acceptExtraMoves, declineExtraMoves, adBusy,
    chooseArchive, returnToday, closeHelp,
  } = game;

  return <div className="app-shell bundle-game" onClick={event => {
    if (event.target === event.currentTarget && selected !== null) setSelected(null);
  }}>
    <Topbar onOpenHelp={() => setShowHelp(true)} />
    {(!showHelp || level) && <GameScreen game={game} />}
    {level && progress?.offerPending &&
      <RewardModal onAccept={acceptExtraMoves} onDecline={declineExtraMoves} busy={adBusy} />}
    {showHelp && <HowToPlay onClose={closeHelp} />}
    {showArchive && <Archive session={archiveSession} sessionError={archiveError}
      onClose={closeArchive} onChoose={chooseArchive} onToday={returnToday} />}
    {showStats && <StatsScreen summary={summary} onClose={() => setShowStats(false)} />}
  </div>;
}

'use client';

import { lazy, Suspense, useEffect, useState } from 'react';
import { OFFICIAL_UPDATE } from '@/lib/guide-data';
import './handbook-shell.css';

const GuideApp = lazy(() => import('./guide-app'));
const handbook = 'https://dada-survivor-guide.streamlit.app/';

function readDestination() {
  const query = new URLSearchParams(window.location.search);
  const article = query.get('guide');
  const target = new URL(handbook);
  if (article && /^[a-z0-9-]{1,100}$/.test(article)) {
    target.searchParams.set('guide', article);
  }
  const classic = query.get('classic') === '1' ||
    /^#(top|advisor|action-plan|gear-plan|collectible-plan|latest|guide-library|meta|builds|characters|character-[\w-]+)$/.test(window.location.hash);
  const direct = target.href;
  target.searchParams.set('embed', 'true');
  return { classic, direct, embed: target.href };
}

export default function Home() {
  const [destination, setDestination] = useState<ReturnType<typeof readDestination>>();
  useEffect(() => {
    const refresh = () => setDestination(readDestination());
    refresh();
    window.addEventListener('popstate', refresh);
    window.addEventListener('hashchange', refresh);
    return () => {
      window.removeEventListener('popstate', refresh);
      window.removeEventListener('hashchange', refresh);
    };
  }, []);

  const loading = (
    <div role="status" className="handbook-loading">
      <strong>噠噠攻略站</strong>
      <p>{OFFICIAL_UPDATE.headline}</p>
      <a href={handbook}>直接開啟攻略</a>
    </div>
  );
  if (!destination) return loading;
  if (destination.classic) {
    return <Suspense fallback={loading}><GuideApp /></Suspense>;
  }
  return (
    <main className="handbook-shell">
      <iframe title="噠噠特攻攻略與我的配置" src={destination.embed} allow="clipboard-write; fullscreen" />
      <nav aria-label="其他開啟方式">
        <a href={destination.direct} target="_blank" rel="noreferrer">直接開啟攻略</a>
        <a href="?classic=1">舊版配裝與收藏</a>
      </nav>
    </main>
  );
}

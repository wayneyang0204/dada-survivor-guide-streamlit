import type { Metadata } from 'next';
import { Geist, Geist_Mono } from 'next/font/google';
import './globals.css';

const geistSans = Geist({
  variable: '--font-geist-sans',
  subsets: ['latin'],
});

const geistMono = Geist_Mono({
  variable: '--font-geist-mono',
  subsets: ['latin'],
});

export const metadata: Metadata = {
  metadataBase: new URL('https://dada-survivor-guide.wayne111wrtfc.chatgpt.site'),
  title: '噠噠攻略站｜噠噠特攻最新攻略與配裝',
  description: '噠噠特攻攻略站每週一查核官方公告與兌換碼。上傳截圖，查看實戰配裝、升級順序與活動試算。',
  openGraph: {
    title: '噠噠攻略站',
    description: '實戰配裝、升級路線與活動試算，每週一查核兌換碼。',
    type: 'website',
    locale: 'zh_TW',
    images: [
      {
        url: '/dada-guide-hero.png',
        width: 1672,
        height: 941,
        alt: '噠噠攻略站的特工在城市街道迎戰怪物',
      },
    ],
  },
  twitter: {
    card: 'summary_large_image',
    title: '噠噠攻略站',
    description: '實戰配裝、升級路線與活動試算，每週一查核兌換碼。',
    images: ['/dada-guide-hero.png'],
  },
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="zh-Hant" className="dark">
      <body
        className={`${geistSans.variable} ${geistMono.variable} antialiased`}
      >
        {children}
      </body>
    </html>
  );
}

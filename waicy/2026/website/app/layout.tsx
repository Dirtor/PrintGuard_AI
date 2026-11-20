import { LanguageProvider } from '@/lib/i18n'
import type { Metadata } from 'next'
import localFont from 'next/font/local'
import './globals.css'
const fraunces = localFont({ src: '../public/fonts/fraunces-latin.woff2', weight: '100 900', variable: '--font-fraunces', display: 'swap' })
const dmSans = localFont({ src: '../public/fonts/dm-sans-latin.woff2', weight: '100 1000', variable: '--font-dm-sans', display: 'swap' })

export const metadata: Metadata = {
  title: 'PrintGuard AI - 3D Printing Risk Prediction',
  description: 'Cinematic file-first 3D printing risk prediction',
}

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="zh-CN" className={`${fraunces.variable} ${dmSans.variable}`}>
      <body className="font-ui antialiased"><LanguageProvider>{children}</LanguageProvider></body>
    </html>
  )
}

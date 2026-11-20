'use client'

import { createContext, useCallback, useContext, useEffect, useState, type ReactNode } from 'react'
import pairs from './translations.json'

type Language = 'zh' | 'en'
const KEY = 'printguard.language'
const zh = new Map<string, string>()
const en = new Map<string, string>()
for (const [chinese, english] of pairs) {
  zh.set(chinese, chinese); zh.set(english, chinese)
  en.set(chinese, english); en.set(english, english)
}
const LanguageContext = createContext({ language: 'zh' as Language, setLanguage: (_: Language) => {}, t: (text: string) => zh.get(text) ?? text })

export function LanguageProvider({ children }: { children: ReactNode }) {
  const [language, setLanguage] = useState<Language>('zh')
  useEffect(() => {
    try { const saved = localStorage.getItem(KEY); if (saved === 'en' || saved === 'zh') setLanguage(saved) } catch {}
  }, [])
  useEffect(() => { document.documentElement.lang = language === 'zh' ? 'zh-CN' : 'en' }, [language])
  const choose = useCallback((next: Language) => {
    setLanguage(next)
    try { localStorage.setItem(KEY, next) } catch {}
  }, [])
  const t = useCallback((text: string) => (language === 'zh' ? zh : en).get(text) ?? text, [language])
  return <LanguageContext.Provider value={{ language, setLanguage: choose, t }}>{children}</LanguageContext.Provider>
}
export function useLanguage() { return useContext(LanguageContext) }

export function LanguageSwitcher() {
  const { language, setLanguage } = useLanguage()
  return <nav aria-label={language === 'zh' ? '选择语言' : 'Choose language'} className="order-1 sm:order-2 flex min-h-[44px] overflow-hidden rounded-xl border border-[#8aa8b5] bg-white/90 text-sm shadow-sm">
    {(['zh', 'en'] as const).map(code => <button key={code} type="button" lang={code === 'zh' ? 'zh-CN' : 'en'} aria-pressed={language === code} onClick={() => setLanguage(code)} className={`min-h-[44px] px-3 transition focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-[-3px] focus-visible:outline-[#255849] ${language === code ? 'bg-[#255849] text-white' : 'text-[#344751] hover:bg-[#e8f0ec]'}`}>{code === 'zh' ? '中文' : 'English'}</button>)}
  </nav>
}

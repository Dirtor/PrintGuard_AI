import type { Metadata } from "next"
import "./globals.css"

export const metadata: Metadata = {
  title: "PrintGuard AI - 3D Printing Risk Prediction",
  description: "File-first 3D Printing Risk Prediction Platform",
}

export default function RootLayout({
  children,
}: {
  children: React.ReactNode
}) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  )
}


import type { Metadata } from "next"; // Import Next.js metadata types

import type { ReactNode } from "react"; // Import the React children type

import "./globals.css"; // Load the global application stylesheet

export const metadata: Metadata = {
  title: "VoxEval AI | Speech Intelligence Research", // Define the browser tab title

  description:
    "A research platform for evaluating speech conversational artificial intelligence systems.", // Describe the research platform

  applicationName: "VoxEval AI", // Define the application identity

  keywords: [
    "Artificial Intelligence",
    "Speech Recognition",
    "Large Language Models",
    "Text to Speech",
    "AI Evaluation",
    "Conversational AI",
  ], // Define application search keywords

  icons: {
    icon: "/voxeval-icon.svg", // Use the custom application icon
  },
};

interface RootLayoutProps {
  children: ReactNode; // Define the nested application content
}

export default function RootLayout({
  children,
}: RootLayoutProps) {
  return (
    <html lang="en" className="h-full antialiased">
      <body className="min-h-full">
        {children}
      </body>
    </html>
  ); // Render the root application structure
}

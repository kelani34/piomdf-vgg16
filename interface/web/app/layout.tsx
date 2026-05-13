import type { Metadata } from "next";
import "./globals.css";
import { AuthProvider } from "@/components/console/auth-provider";
import { ReduxProvider } from "@/components/console/redux-provider";
import { ConsoleShell } from "@/components/console/hud";

export const metadata: Metadata = {
  title: "Analysis Console",
  description: "Malware scan review, evidence, history, and reports.",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en" className="dark">
      <body className="min-h-screen antialiased">
        <AuthProvider>
          <ReduxProvider>
            <ConsoleShell>{children}</ConsoleShell>
          </ReduxProvider>
        </AuthProvider>
      </body>
    </html>
  );
}

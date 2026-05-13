import NextAuth from "next-auth";
import GitHub from "next-auth/providers/github";

export const { auth, handlers, signIn, signOut } = NextAuth({
  secret: process.env.AUTH_SECRET,
  trustHost: true,
  pages: {
    signIn: "/signin",
  },
  providers: [GitHub],
  callbacks: {
    jwt({ token, profile }) {
      if (profile?.id) {
        token.userId = String(profile.id);
      }
      return token;
    },
    session({ session, token }) {
      if (session.user) {
        session.user.id = String(token.userId || token.sub || "");
      }
      return session;
    },
  },
});

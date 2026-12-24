import type { Metadata } from "next";
import { SessionView } from "../../components/auth/session-view";

export const metadata: Metadata = { title: "Suas empresas" };

export default function CompaniesPage() {
  return <SessionView />;
}

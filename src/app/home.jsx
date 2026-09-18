import { router } from "expo-router";
import HomeDashboard from "@/features/home/components/HomeDashboard";
import useAuth from "@/hooks/useAuth";

export default function HomeScreen() {
  const { signOut, user } = useAuth();

  async function handleLogout() {
    await signOut();
    router.replace("/");
  }

  return <HomeDashboard onLogout={handleLogout} user={user} />;
}

import { router } from "expo-router";
import DashboardScreen from "@/components/DashboardScreen";
import useAuth from "@/hooks/useAuth";

export default function HomeScreen() {
  const { signOut, user } = useAuth();

  async function handleLogout() {
    await signOut();
    router.replace("/");
  }

  return <DashboardScreen onExit={handleLogout} user={user} />;
}

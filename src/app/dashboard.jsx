import { useRouter } from "expo-router";
import DashboardScreen from "../components/DashboardScreen";

export default function Dashboard() {
  const router = useRouter();

  return <DashboardScreen onExit={() => router.replace("/")} />;
}

import { Outlet } from "react-router";
import NavBar from "../components/NavigationBar";

export default function AppLayout() {
  return (
    <div className="app-layout">
      <NavBar />
      <main>
        <Outlet />
      </main>
    </div>
  );
}
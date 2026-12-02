import { Outlet } from "react-router";
import NavBar from "../components/NavigationBar";
import { ChatProvider } from "@/context/ChatContext";

export default function AppLayout() {
  return (
    <div className="app-layout">
      <ChatProvider>
        <NavBar />
        <main>
          <Outlet />
        </main>
      </ChatProvider>
    </div>
  );
}
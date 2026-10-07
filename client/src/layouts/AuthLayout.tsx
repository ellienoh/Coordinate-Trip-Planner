import { Outlet } from "react-router";
import logo from "../assets/CoordinateLogoWhite.png"
import "./Auth.css"

export default function AuthLayout() {
  return (
    <div className="auth-page">
      <img src={logo} alt="Coordinate" className="auth-logo" />
      <Outlet />
    </div>
  );
}
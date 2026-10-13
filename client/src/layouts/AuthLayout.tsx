import { Outlet } from "react-router";
import logo from "../assets/CoordinateLogoWhite.png"
import "./Auth.css"
import { useEffect, useState } from "react";
import { useNavigate } from "react-router";
import { API_BASE } from "../config";

export default function AuthLayout() {

  const [checking, set_checking] = useState(true);
  const navigate = useNavigate();
      useEffect(() => {
          fetch(`${API_BASE}/api/auth/me`, { credentials: "include" })
              .then(res => {
                  if (res.ok) {
                      navigate("/home", { replace: true });
                  } else {
                      set_checking(false);
                  }
              })
              .catch(() => set_checking(false));
      }, [navigate]);
  
      if (checking) return null;
      
  return (
    <div className="auth-page">
      <img src={logo} alt="Coordinate" className="auth-logo" />
      <Outlet />
    </div>
  );
}
import "bootstrap/dist/css/bootstrap.min.css";
import { Dropdown, Nav, Navbar, NavDropdown, NavItem} from "react-bootstrap";
import { NavLink } from "react-router";

export default function NavigationBar() {
  return (
    <Navbar expand bg="light">
      <Navbar.Brand href="/">Coordinate</Navbar.Brand>
        <Nav className="ms-auto gap-4 flex-row justify-content-end">
          <NavLink to="/" end>Home</NavLink>
          <NavLink to="/trips">Trips</NavLink>
          <NavLink to="/organizations">Organizations</NavLink>
          <NavLink to="/messages">Messages</NavLink>
          <NavLink to="/profile">Profile</NavLink>

          {/* 
          you can put testing links in dropdown to see your page
          */}

          <NavDropdown title="Testing" align="end">
            <NavDropdown.Item as={NavLink} to="/login">Login</NavDropdown.Item>
            <NavDropdown.Item as={NavLink} to="/signup">Sign Up</NavDropdown.Item>
            <NavDropdown.Item as={NavLink} to="trips/:trip_id/invite">Trip Invite</NavDropdown.Item>
          </NavDropdown>
        </Nav>
    </Navbar>
  );
}
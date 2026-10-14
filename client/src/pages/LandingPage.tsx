import styles from './LandingPage.module.css';
import logo from '../assets/CoordinateLogoWhite.png';
import { Link } from 'react-router';

export default function LandingPage() {
  return (
    <main className={styles.page}>
      <img src={logo} alt="Coordinate" className={styles.logo} />
      <h1 className={styles.tagline}>Plan trips together, all in one place.</h1>
      <p className={styles.subtext}>
        Build a shared itinerary, invite friends, and keep everyone on the same schedule.
      </p>
      <div className={styles.actions}>
        <Link to="/signup" className={styles.primary}>Get started</Link>
        <Link to="/login" className={styles.secondary}>Log in</Link>
      </div>
    </main>
  );
}
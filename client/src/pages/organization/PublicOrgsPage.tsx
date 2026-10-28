import {useEffect, useState} from "react";
import {useNavigate} from "react-router";
import { API_BASE } from "@/config";
import ConfirmDeleteModal from "@/components/ConfirmDeleteModal";
import type { Organization } from "@/types/Organization";

export default function PublicOrgsPage() {
    const navigate = useNavigate();
    const [orgs, set_orgs] = useState<Organization[]>([]);
    const [loading, set_loading] = useState(true);
    const [error, set_error] = useState<string | null>(null);
    const [will_delete, set_will_delete] = useState(false);
    const [pending_id, set_pending_id] = useState(0);

    useEffect(() => {
        async function loadOrgs() {
            try {
                const res = await fetch(`${API_BASE}/api/orgs/public_orgs`);
                const data = await res.json();
                if (!res.ok) throw new Error(data.error || 'Could not load organizations.');
                set_orgs(data);
            } catch (err) {
                set_error(err instanceof Error ? err.message : 'Something went wrong.');
            } finally {
                set_loading(false);
            }
        }
        loadOrgs();
    }, []);
    
    return (

        <div className="org-menu-page">
            <h1 className="org-menu-title">Organizations</h1>

            {loading && <p className="org-menu-loading">Loading...</p>}
            {error && <p className="org-menu-error">{error === "Authentication required" ? "Log in to view your organizations." : error}</p>}
            {!loading && !error && orgs.length === 0 && <p className="org-menu-empty">
                No public organizations. Weird, right?!
            </p>}

            <div className="org-list">
                {orgs.map((item) => (
                    <div key={item.id} className="org-item">
                        <div className="org-item-details">
                            <div className="org-title-container">
                                <h2 className="org-title">{item.title}</h2>
                            </div>
                            <p className="org-about">{item.about}</p>
                        </div>
                        <div className="org-item-actions">
                            <button className="view-org-details-button" onClick={() => {navigate(`/orgs/${item.id}`); }}>
                                View More
                            </button>
                        </div>
                    </div>
                ))}
            </div>
        </div>
    );
}
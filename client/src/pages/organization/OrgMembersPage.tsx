import { useState, useEffect } from "react";
import { useNavigate } from "react-router";
import { API_BASE } from "@/config";

export default function OrgMembersPage() {
    const [members, set_members] = useState<any[]>([]);
    const [loading, set_loading] = useState(true);
    const [error, set_error] = useState<string | null>(null);
    const org_id = window.location.pathname.split('/')[2];

    useEffect(() => {
        async function fetchMembers() {
            try {
                const res = await fetch(`${API_BASE}/api/orgs/${org_id}`);
                const data = await res.json();
                if (!res.ok) throw new Error(data.error || 'An error occured while fetching organization members.');
                set_members(data.members);
            }
            catch (err) {
                set_error('Could not load members.');
                console.error(err);
            }
            finally {
                set_loading(false);
            }
        }
        fetchMembers();
    }, []);

    return (
        <h1>Members</h1>
    );
};
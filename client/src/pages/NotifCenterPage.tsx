import { ToastContainer, toast } from 'react-toastify';
export default function NotifCenterPage() {
    const notify = () => toast('Wow so easy !');

    return (
        <div>
            <h1>notif center</h1>
            <div className="grid place-items-center h-dvh bg-zinc-900/15">
                <button onClick={notify}>Notify !</button>
                <ToastContainer />
            </div>
        </div>
    )
}
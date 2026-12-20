import { Bell, Eye, IndianRupee, LayoutDashboard, LogOut, Search, Settings } from "lucide-react";
import { Link, NavLink, Navigate, Outlet, useLocation } from "react-router-dom";
import { DemoBanner, Logo, Spinner } from "../components/ui";
import { useAuth } from "../context/auth";
import { useHealth, useNotifications } from "../hooks";

const NAV = [
  ["/dashboard", "Dashboard", LayoutDashboard], ["/search", "Find products", Search],
  ["/prices", "Compare prices", IndianRupee],
  ["/watchlist", "Watchlist", Eye], ["/settings", "Settings", Settings],
] as const;

export function AppLayout() {
  const { user, loading, signOut } = useAuth();
  const location = useLocation();
  const health = useHealth();
  if (loading) return <Spinner label="Restoring your session" />;
  if (!user) return <Navigate to="/login" state={{ from: location.pathname }} replace />;
  return <Shell demo={health.data?.demo_mode} offline={health.isError} onSignOut={signOut} />;
}

function Shell({ demo, offline, onSignOut }: { demo?: boolean; offline: boolean; onSignOut: () => void }) {
  const notifications = useNotifications();
  const unread = notifications.data?.items.filter((n) => !n.is_read).length ?? 0;
  return (
    <>
      <header className="sticky top-0 z-30 bg-navy text-white shadow-md">
        {demo && <div className="bg-white"><DemoBanner /></div>}
        {offline && <p role="alert" className="bg-rose-500/20 px-4 py-1.5 text-center text-xs text-rose-200">The backend is not reachable.</p>}
        <div className="mx-auto flex max-w-7xl flex-wrap items-center gap-x-6 gap-y-2 px-4 py-3">
          <Link to="/dashboard"><Logo /></Link>
          <nav className="order-last flex w-full gap-1 overflow-x-auto md:order-none md:w-auto" aria-label="Main">
            {NAV.map(([to, label, Icon]) => (
              <NavLink key={to} to={to} className={({ isActive }) =>
                `flex shrink-0 items-center gap-2 border-b-2 px-3 py-1.5 text-sm ${isActive ? "border-leaf text-white" : "border-transparent text-white/70 hover:text-white"}`}>
                <Icon className="size-4" aria-hidden />{label}
              </NavLink>
            ))}
          </nav>
          <div className="ml-auto flex items-center gap-1">
            <Link to="/dashboard#alerts" className="relative rounded-full p-2 text-white hover:bg-navy-light" aria-label={`${unread} unread alerts`}>
              <Bell className="size-5" />
              {unread > 0 && <span className="absolute right-0 top-0 grid min-w-4 place-items-center rounded-full bg-leaf px-1 text-[10px] font-bold text-navy">{unread}</span>}
            </Link>
            <button type="button" onClick={onSignOut} className="flex items-center gap-1.5 rounded-full px-3 py-1.5 text-sm text-white/80 hover:bg-navy-light hover:text-white">
              <LogOut className="size-4" aria-hidden />Log out
            </button>
          </div>
        </div>
      </header>
      <main className="mx-auto max-w-7xl px-4 py-8"><Outlet /></main>
    </>
  );
}

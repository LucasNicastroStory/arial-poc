import { Outlet } from "react-router-dom";
import { Header } from "./Header";

export function Layout() {
  return (
    <div className="shell">
      <Header />
      <main className="content">
        <Outlet />
      </main>
      <footer className="foot">
        Synthetic data only. Email goes to the local mail catcher, never to real addresses.
      </footer>
    </div>
  );
}

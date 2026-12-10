import { Navigate, Route, Routes } from "react-router-dom";
import { useActingUser } from "./ActingUser";
import { Layout } from "./Layout";
import { SystemPage } from "./SystemPage";
import { QueuePage } from "../features/intake/QueuePage";
import { IntakePage } from "../features/intake/IntakePage";
import { ReviewPage } from "../features/intake/ReviewPage";
import { PortfolioPage } from "../features/portfolio/PortfolioPage";
import { Loan360Page } from "../features/loan360/Loan360Page";

function Home() {
  const { me, can } = useActingUser();
  if (!me) return null;
  return <Navigate to={can("INTAKE_READ") ? "/intake" : "/loans"} replace />;
}

export function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route index element={<Home />} />
        <Route path="intake" element={<QueuePage />} />
        <Route path="intakes/:id" element={<IntakePage />} />
        <Route path="intakes/:id/review" element={<ReviewPage />} />
        <Route path="loans" element={<PortfolioPage />} />
        <Route path="loans/:id" element={<Loan360Page />} />
        <Route path="system" element={<SystemPage />} />
        <Route path="*" element={<p className="empty">Page not found.</p>} />
      </Route>
    </Routes>
  );
}

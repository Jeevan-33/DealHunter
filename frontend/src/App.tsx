import { Navigate, Route, Routes } from "react-router-dom";
import { AppLayout } from "./layouts/AppLayout";
import Auth from "./pages/Auth";
import Compare from "./pages/Compare";
import Dashboard from "./pages/Dashboard";
import Landing from "./pages/Landing";
import PriceCompare from "./pages/PriceCompare";
import ProductDetail from "./pages/ProductDetail";
import Results from "./pages/Results";
import SearchPage from "./pages/SearchPage";
import SettingsPage from "./pages/SettingsPage";
import WatchlistPage from "./pages/WatchlistPage";

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<Landing />} />
      <Route path="/login" element={<Auth key="login" mode="login" />} />
      <Route path="/register" element={<Auth key="register" mode="register" />} />
      <Route element={<AppLayout />}>
        <Route path="/dashboard" element={<Dashboard />} />
        <Route path="/search" element={<SearchPage />} />
        <Route path="/search/:id" element={<Results />} />
        <Route path="/compare" element={<Compare />} />
        <Route path="/prices" element={<PriceCompare />} />
        <Route path="/products/:id" element={<ProductDetail />} />
        <Route path="/watchlist" element={<WatchlistPage />} />
        <Route path="/settings" element={<SettingsPage />} />
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}

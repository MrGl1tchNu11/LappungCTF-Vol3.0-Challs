import { BrowserRouter, Route, Routes } from "react-router-dom";
import { Layout } from "./components/Layout.tsx";
import { Browse } from "./pages/Browse.tsx";
import { Detail } from "./pages/Detail.tsx";
import { History } from "./pages/History.tsx";
import { Home } from "./pages/Home.tsx";
import { Review } from "./pages/Review.tsx";
import { Submit } from "./pages/Submit.tsx";
export function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<Home />} />
        <Route path="/browse" element={<Browse />} />
        <Route path="/history" element={<History />} />
        <Route path="/submit" element={<Submit />} />
        <Route path="/m/:id" element={<Detail />} />
        <Route path="/review/:id" element={<Review />} />
        <Route
          path="*"
          element={
            <Layout>
              <p style={{ padding: "48px 0", color: "var(--muted)" }}>
                this page isn't here yet.
              </p>
            </Layout>
          }
        />
      </Routes>
    </BrowserRouter>
  );
}

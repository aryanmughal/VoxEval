import AppHeader from "@/components/layout/AppHeader";
import PerformanceDashboard from "@/components/metrics/PerformanceDashboard";

export default function ResearchPage() {
  return (
    <>
      <AppHeader page="/research" />
      <main className="vox-analysis px-4 py-6 sm:px-6">
        <PerformanceDashboard />
      </main>
    </>
  );
}

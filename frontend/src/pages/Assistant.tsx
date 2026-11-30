import { useLocation, useNavigate } from "react-router-dom";
import ChatPanel from "../components/ChatPanel";

export default function Assistant() {
  const loc = useLocation();
  const nav = useNavigate();
  const initial = (loc.state as { message?: string } | null)?.message;
  return (
    <div className="mx-auto flex h-[calc(100dvh-57px-64px)] max-w-3xl flex-col bg-surface lg:h-full lg:border-x lg:border-border">
      <ChatPanel initialMessage={initial} onConsumedInitial={() => nav(".", { replace: true, state: null })} />
    </div>
  );
}

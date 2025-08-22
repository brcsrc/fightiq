import { Activity, Footprints, Dumbbell, Hand, Target, PersonStanding, Sword, Handshake, Wrench } from "lucide-react";

export const TYPE_ICONS: Record<string, React.ComponentType<{ className?: string }>> = {
  "Run": Footprints,
  "Strength & Conditioning": Dumbbell,
  "Padwork": Hand,
  "Bagwork": Target,
  "Shadowboxing": PersonStanding,
  "Jump Rope": Activity,
  "Sparring": Sword,
  "Clinching": Handshake,
  "Drilling": Wrench,
  "Workout": Activity,
};

export const iconForType = (name: string) => TYPE_ICONS[name] ?? Activity;

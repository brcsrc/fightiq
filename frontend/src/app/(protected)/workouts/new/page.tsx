"use client";
import Protected from "@/hooks/Protected";
import TopNav from "@/components/common/TopNav";
import { Card } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { useForm } from "react-hook-form";
import api from "@/lib/api";
import { useRouter } from "next/navigation";

type Form = {
  name: string;             // UI only -> maps to source_name
  workout_type: string;     // will hold the numeric ID as a string ("1","2",...)
  distance?: number;
  calories?: number;
  avg_hr?: number;
  duration?: number;        // minutes in the UI -> convert to seconds
  date?: string;            // YYYY-MM-DD
  notes?: string;
};

const TYPE_OPTIONS: Array<{ id: number; label: string }> = [
  { id: 1, label: "Run" },
  { id: 2, label: "Padwork" },
  { id: 3, label: "Clinching" },
  { id: 4, label: "Workout" },
  { id: 5, label: "Strength & Conditioning" },
  { id: 6, label: "Bagwork" },
  { id: 7, label: "Shadowboxing" },
  { id: 8, label: "Jump Rope" },
  { id: 9, label: "Sparring" },
  { id: 10, label: "Drilling" },
];

export default function NewWorkoutPage() {
  const { register, handleSubmit, formState: { isSubmitting } } = useForm<Form>();
  const router = useRouter();

  async function onSubmit(values: Form) {
    const payload = {
      workout_type: Number(values.workout_type),                  // FK id
      duration: values.duration ? Math.round(values.duration * 60) : 0, // sec
      calories: values.calories ?? null,
      distance: values.distance ?? null,
      avg_hr: values.avg_hr ?? null,
      date: values.date || undefined,
      notes: values.notes || null,
      source_name: values.name?.trim() || null,                 
    };

    await api.post("/workouts/", payload);
    router.replace("/workouts");
  }

  return (
    <Protected>
      <TopNav />
      <main className="container mx-auto p-4">
        <Card className="p-6 space-y-3 max-w-xl">
          <h1 className="text-xl font-semibold">Add Manual Workout</h1>
          <form onSubmit={handleSubmit(onSubmit)} className="grid gap-3">
            <Input placeholder="Name (e.g., Afternoon Run)" {...register("name")} />

            <select
              {...register("workout_type", { required: true })}
              className="w-full rounded-md border border-input bg-background px-3 py-2 text-sm"
            >
              <option value="">Select Workout Type</option>
              {TYPE_OPTIONS.map((t) => (
                <option key={t.id} value={t.id}>{t.label}</option>
              ))}
            </select>

            <Input placeholder="Duration (minutes)" type="number" step="1" {...register("duration", { valueAsNumber: true })} />
            <Input placeholder="Distance (km)" type="number" step="0.01" {...register("distance", { valueAsNumber: true })} />
            <Input placeholder="Calories" type="number" step="1" {...register("calories", { valueAsNumber: true })} />
            <Input placeholder="Avg HR" type="number" step="1" {...register("avg_hr", { valueAsNumber: true })} />
            <Input placeholder="Date (YYYY-MM-DD)" type="date" {...register("date")} />
            <Input placeholder="Notes" {...register("notes")} />

            <Button disabled={isSubmitting}>Save</Button>
          </form>
        </Card>
      </main>
    </Protected>
  );
}

"use client";
import { useForm } from "react-hook-form";
import { z } from "zod";
import { zodResolver } from "@hookform/resolvers/zod";
import { useRouter } from "next/navigation";
import { Card } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import Link from "next/link";
import { useState } from "react";
import { loginApi } from "@/lib/api";

const Schema = z.object({
  username: z.string().min(3, "Enter your username"),
  password: z.string().min(8, "Password must be at least 8 characters"),
});

type FormData = z.infer<typeof Schema>;

export default function LoginPage() {
  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<FormData>({ resolver: zodResolver(Schema) });

  const [serverError, setServerError] = useState<string | null>(null);
  const router = useRouter();

  async function onSubmit(values: FormData) {
    setServerError(null);
    try {
      await loginApi(values.username, values.password);
      router.replace("/dashboard");
    } catch (e: any) {
      setServerError(e?.message || "Login failed");
    }
  }

  return (
    <div className="flex items-center justify-center min-h-[80vh] p-4">
      <Card className="w-full max-w-md p-6 space-y-4">
        <h1 className="text-2xl font-semibold">Sign in</h1>

        {serverError && (
          <p className="text-sm text-red-600 break-words">{serverError}</p>
        )}

        <form onSubmit={handleSubmit(onSubmit)} className="space-y-3" noValidate>
          <div>
            <Input placeholder="Username" {...register("username")} />
            {errors.username && (
              <p className="text-sm text-red-500">{errors.username.message}</p>
            )}
          </div>
          <div>
            <Input
              placeholder="Password"
              type="password"
              {...register("password")}
            />
            {errors.password && (
              <p className="text-sm text-red-500">{errors.password.message}</p>
            )}
          </div>

          <Button className="w-full" type="submit" disabled={isSubmitting}>
            {isSubmitting ? "Signing in..." : "Sign in"}
          </Button>
        </form>

        <p className="text-sm">
          Don’t have an account?{" "}
          <Link className="underline" href="/signup">
            Create one
          </Link>
        </p>

        {/* 👇 Back to home button */}
        <Button asChild variant="outline" className="w-full mt-2">
          <Link href="/">← Back to Home</Link>
        </Button>
      </Card>
    </div>
  );
}

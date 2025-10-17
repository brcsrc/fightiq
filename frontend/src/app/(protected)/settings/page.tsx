// app/(protected)/settings/page.tsx
"use client";

import Protected from "@/hooks/Protected";
import TopNav from "@/components/common/TopNav";
import { Card } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Label } from "@/components/ui/label";
import { Input } from "@/components/ui/input";
import { useMe, useUpdateMe, useChangePassword } from "@/hooks/me";
import { useEffect, useState } from "react";
import { toast } from "sonner";

export default function SettingsPage() {
  const { data: me, isLoading } = useMe();
  const updateMe = useUpdateMe();
  const changePw = useChangePassword();

  const [username, setUsername] = useState("");
  const [email, setEmail] = useState("");

  const [oldPw, setOldPw] = useState("");
  const [newPw, setNewPw] = useState("");

  useEffect(() => {
    if (me) {
      setUsername(me.username || "");
      setEmail(me.email || "");
    }
  }, [me]);

  const saveProfile = async () => {
    try {
      await updateMe.mutateAsync({ username, email });
      toast.success("Profile updated");
    } catch (e: any) {
      toast.error(parseErr(e));
    }
  };

  const savePassword = async () => {
    try {
      await changePw.mutateAsync({ old_password: oldPw, new_password: newPw });
      setOldPw(""); setNewPw("");
      toast.success("Password changed");
    } catch (e: any) {
      toast.error(parseErr(e));
    }
  };

  return (
    <Protected>
      <TopNav />
      <main className="container mx-auto p-4 space-y-6">
        <h1 className="text-2xl font-bold">Settings</h1>

        {/* Profile */}
        <Card className="p-4 space-y-4">
          <div className="text-lg font-semibold">Profile</div>
          {isLoading ? (
            <div className="h-16 animate-pulse rounded bg-muted/30" />
          ) : (
            <>
              <div className="grid gap-4 md:grid-cols-2">
                <div className="space-y-2">
                  <Label>Username</Label>
                  <Input value={username} onChange={(e) => setUsername(e.target.value)} />
                </div>
                <div className="space-y-2">
                  <Label>Email</Label>
                  <Input type="email" value={email} onChange={(e) => setEmail(e.target.value)} />
                </div>
              </div>
              <div className="flex gap-3">
                <Button onClick={saveProfile} disabled={updateMe.isPending}>
                  {updateMe.isPending ? "Saving..." : "Save changes"}
                </Button>
              </div>
            </>
          )}
        </Card>

        {/* Password */}
        <Card className="p-4 space-y-4">
          <div className="text-lg font-semibold">Change password</div>
          <div className="grid gap-4 md:grid-cols-2">
            <div className="space-y-2">
              <Label>Current password</Label>
              <Input type="password" value={oldPw} onChange={(e) => setOldPw(e.target.value)} />
            </div>
            <div className="space-y-2">
              <Label>New password</Label>
              <Input type="password" value={newPw} onChange={(e) => setNewPw(e.target.value)} />
            </div>
          </div>
          <div className="flex gap-3">
            <Button onClick={savePassword} disabled={changePw.isPending}>
              {changePw.isPending ? "Updating..." : "Update password"}
            </Button>
          </div>
        </Card>
      </main>
    </Protected>
  );
}

function parseErr(e: any): string {
  // DRF error shapes
  const data = e?.response?.data;
  if (!data) return "Something went wrong";
  if (typeof data === "string") return data;
  const firstKey = Object.keys(data)[0];
  const val = (firstKey && data[firstKey]) || data?.detail;
  if (Array.isArray(val)) return val.join(", ");
  if (typeof val === "string") return val;
  try { return JSON.stringify(data); } catch { return "Error"; }
}

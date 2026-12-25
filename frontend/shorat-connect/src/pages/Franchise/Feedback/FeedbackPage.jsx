import React from "react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";

export default function FeedbackSystem() {
  return (
    <div className="p-6">
      <h1 className="mb-2 text-2xl font-bold">Student Feedback</h1>
      <Card>
        <CardHeader><CardTitle>Feedback records</CardTitle></CardHeader>
        <CardContent>
          <p className="text-sm text-gray-600">
            Feedback is not connected to a persistent backend model or API in this repository.
            No sample feedback is shown as if it were real student submissions.
          </p>
        </CardContent>
      </Card>
    </div>
  );
}

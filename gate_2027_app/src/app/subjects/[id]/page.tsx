import manifest from "../../../../public/data/manifest.json";
import { SubjectReaderClient } from "./SubjectReaderClient";

export function generateStaticParams() {
  return manifest.subjects.map((s) => ({ id: s.id }));
}

export default async function SubjectDetailPage({
  params,
}: {
  params: Promise<{ id: string }>;
}) {
  const { id } = await params;
  return <SubjectReaderClient subjectId={id} />;
}

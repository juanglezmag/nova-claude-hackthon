import { photoFor } from "@/lib/people-photo";

/** A stock photo for someone with no photo of their own (see lib/people-photo.ts). Decorative: the name is next to it. */
export function Portrait({ name, className = "" }: { name: string; className?: string }) {
  // eslint-disable-next-line @next/next/no-img-element -- small local JPEGs, nothing for next/image to gain here
  return <img src={photoFor(name)} alt="" className={`object-cover ${className}`} />;
}

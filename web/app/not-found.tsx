import { ButtonLink, PageTitle, TextLink } from "@/components/ui";

export const metadata = { title: "Page not found · Beforehand" };

/** A wrong or old link: say so in plain words and give the two ways back in. */
export default function NotFound() {
  return (
    <div className="space-y-6">
      <PageTitle title="This page is not here">
        <p>The link may be old, or the profile it pointed to was deleted.</p>
      </PageTitle>
      <div className="flex flex-wrap items-center gap-x-6 gap-y-3">
        <ButtonLink href="/join">Join the fair</ButtonLink>
        <TextLink href="/">See the fair</TextLink>
      </div>
    </div>
  );
}

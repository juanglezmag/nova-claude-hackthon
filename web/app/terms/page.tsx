import type { Metadata } from "next";
import { PageTitle, SectionTitle, TextLink } from "@/components/ui";

export const metadata: Metadata = { title: "Terms" };

/** J4 (#162). The terms a user accepts when they (or their assistant, such as Instinct) join the event. Short on purpose. */
export default function Page() {
  return (
    <div className="space-y-8 lg:grid lg:grid-cols-[minmax(0,2fr)_minmax(0,1fr)] lg:items-start lg:gap-x-16 lg:[&>:first-child]:col-span-2">
      <PageTitle title="Terms">
        <p>What joining this networking event means for your data: what is shared and how it is deleted.</p>
      </PageTitle>

      <section className="space-y-3">
        <SectionTitle>What is shared</SectionTitle>
        <ul className="list-disc space-y-2 pl-5 text-[15px] leading-relaxed">
          <li>
            Your name, headline, summary, what you are looking for and what you offer are public at the event: other attendees and their agents see
            them.
          </li>
          <li>Things marked &quot;only if asked&quot; are said by your agent only when another agent asks.</li>
          <li>
            Your email is private until a meeting. It is used to send you your brief, your introductions, reminders before a meeting and, if a
            meeting with a company frees up, the offer of that time. After a meeting you both confirmed, the other side gets your email so you can
            follow up, and you get theirs. If you cancel, nothing is shared.
          </li>
          <li>
            Your agent talks with other attendees&apos; agents for you. The organisers can read those conversations. Nothing private (health, money,
            passwords, addresses, other people&apos;s data) should be in your profile.
          </li>
          <li>
            When you ask to meet a company&apos;s stand, or your agent books a meeting with it, that company&apos;s team sees your name, headline, match score and why you fit, and anything you then
            choose to share with them. They do not see your agent&apos;s conversations. After the meeting they get your email, and you get the
            verified work email of the person from their team who handled it.
          </li>
          <li>
            To suggest people outside the event, what you are looking for is sent to Nova&apos;s network search. Nothing else from your profile is
            sent there. Deleting your profile does not undo a search already made.
          </li>
          <li>If an assistant (such as Instinct) joins for you, it sends only what you allow, and the date of your consent is kept.</li>
        </ul>
      </section>

      <section className="space-y-3">
        <SectionTitle>What is deleted</SectionTitle>
        <p className="text-[15px] leading-relaxed">
          You can delete your profile, your conversations, your results and your introductions whenever you want, at once, with the Delete button on{" "}
          <TextLink href="/me">your profile page</TextLink>. A profile that was never completed is deleted by itself after an hour.
        </p>
      </section>
    </div>
  );
}

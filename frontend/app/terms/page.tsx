import type { Metadata } from "next";
import Link from "next/link";

import LegalPage from "@/components/LegalPage";
import { CONTACT_EMAIL, SITE_NAME } from "@/lib/site";

export const metadata: Metadata = {
  title: "Terms of Service",
  description: `The rules for using ${SITE_NAME}.`,
  alternates: { canonical: "/terms" },
};

export default function TermsPage() {
  return (
    <LegalPage title="Terms of Service" updated="4 December 2026">
      <p>
        By using {SITE_NAME} you agree to these terms. If you do not agree, please do not use
        the service.
      </p>

      <h2>The service</h2>
      <p>
        {SITE_NAME} is free. Its source code is public under the Business Source License 1.1 on{" "}
        <a href="https://github.com/RavanaYogan/YOGAN-Toolz">GitHub</a>. Features may change,
        and the service may be paused or discontinued at any time.
      </p>

      <h2>Credits</h2>
      <p>
        {SITE_NAME} is built on{" "}
        <a href="https://github.com/RavanaYogan/YOGAN-Toolz">YOGAN-Toolz</a>, the source-available PDF,
        image and video toolkit by <a href="https://github.com/RavanaYogan">Ravana Yogan</a>,
        released under the Business Source License 1.1.
      </p>

      <h2>Your account</h2>
      <ul>
        <li>You are responsible for keeping your sign-in details safe.</li>
        <li>One person per account. Do not share or sell accounts.</li>
      </ul>

      <h2>Acceptable use</h2>
      <p>Do not use {SITE_NAME} to:</p>
      <ul>
        <li>process files you do not have the right to use, or content that is illegal;</li>
        <li>remove protection from documents you are not entitled to open;</li>
        <li>attack, overload, scrape or bypass the limits of the service;</li>
        <li>run automated bulk jobs that degrade the service for others.</li>
      </ul>
      <p>
        Usage limits keep the service free and fair. Accounts that break these rules may be
        suspended.
      </p>

      <h2>Your content</h2>
      <p>
        You keep all rights to your files. We use them only to run the tool you selected and
        delete them automatically, as described in the <Link href="/privacy">Privacy Policy</Link>.
        Keep your own copies of anything important.
      </p>

      <h2>No warranty</h2>
      <p>
        The service is provided &quot;as is&quot;, without warranty of any kind. Results are checked
        automatically, but always review the output before relying on it. To the extent
        permitted by law, we are not liable for any loss arising from using the service.
      </p>

      <h2>Contact</h2>
      <p>
        Questions: <a href={`mailto:${CONTACT_EMAIL}`}>{CONTACT_EMAIL}</a>.
      </p>
    </LegalPage>
  );
}

import { notFound } from "next/navigation";
import Link from "next/link";
import type { ReactNode } from "react";

const repository = process.env.NEXT_PUBLIC_SOURCE_REPO;
const studio = "https://support.google.com/youtube/answer/56100";
const instagram = "https://accountscenter.instagram.com/info_and_permissions/";
const facebook = "https://accountscenter.facebook.com/info_and_permissions/";
const sections: Record<string, { title: string; text: ReactNode }> = {
  help: { title: "How to use", text: <>
    <h2>Download or export from a social link</h2>
    <p>Paste a YouTube video or Short, Instagram Reel or video post, or Facebook video or Reel. Confirm permission and analyze the link. If your administrator has registered an authorized media file, choose a format and prepare your download. Otherwise, follow the export options shown for that platform.</p>
    <h2>Convert a file you already have</h2>
    <p>Choose Upload a file, select a supported video or audio file, then analyze it. Choose a format, prepare the download, and select Save file. You can delete the temporary files from the result card.</p>
    <h2>Frequently asked questions</h2>
    <p><strong>Where do I export my media?</strong> Use <a href={studio}>YouTube Studio or Takeout</a>, <a href={instagram}>Instagram Accounts Center</a>, or <a href={facebook}>Facebook Accounts Center</a>. Instagram may also show Download on a Reel when enabled.</p>
    <p><strong>What file sizes work?</strong> The default is 200 MB and 20 minutes. Your administrator can configure lower limits. Available output formats depend on the file’s streams and resolution.</p>
    <p><strong>Why is a public link unavailable?</strong> Public visibility alone does not grant permission. An official download may also depend on the creator’s settings or the platform’s rules.</p>
    <p><strong>Why did conversion fail?</strong> Try a supported local file with intact audio or video streams, or retry once current jobs finish.</p>
  </> },
  about: { title: "About", text: <>
    <p>Hadi Media Downloader is a no-account media utility for authorized downloads and conversions. It recognizes supported YouTube, Instagram, and Facebook video links and can convert media you provide.</p>
    <p>The web interface sends media directly to a Python worker. FFmpeg handles conversion, and files expire from temporary storage.</p>
  </> },
  privacy: { title: "Privacy", text: <>
    <p>We do not ask for social media login details. The browser saves your theme preference locally. There are no analytics or advertising scripts in the app.</p>
    <p>Submitted links, media, and job data are used to provide the service. Source files and results are stored temporarily. Jobs expire after 15 minutes of inactivity while no worker is active. You can delete temporary files from the result card.</p>
    <p>The worker uses the client IP in memory to rate-limit requests. Download links include an expiring access ticket. The worker’s default launch scripts disable HTTP access logs. The deployment operator should document any additional proxy or hosting logs.</p>
  </> },
  terms: { title: "Terms of use", text: <>
    <p>Submit only media that you own or are permitted to download and process. Follow the source platform’s permissions and terms. Keep applicable attribution when using the resulting files.</p>
    <p>Temporary files can expire, and availability depends on the source and hosting capacity. Keep your own copy of important files.</p>
  </> },
  copyright: { title: "Copyright", text: <>
    <p>Rights holders retain their rights in source media. If a registered source raises a copyright concern, contact the operator of this deployment with the source page, the rights involved, and a way to contact you.</p>
    {repository && <p>For repository and documentation concerns, use the <a href={repository + "/issues"}>project issue tracker</a>.</p>}
  </> },
  "open-source": { title: "Open source", text: <>
    <p>Hadi Media Downloader v1.0.0 is distributed under the MIT license. The source package includes deployment configuration, tests, and dependency notices.</p>
    {repository ? <p><a href={repository}>Browse the GitHub repository</a>.</p> : <p>A public repository link has not been configured for this deployment.</p>}
  </> },
};

export function generateStaticParams() {
  return Object.keys(sections).map((section) => ({ section }));
}

export default async function Content({ params }: { params: Promise<{ section: string }> }) {
  const { section } = await params;
  const page = Object.hasOwn(sections, section) ? sections[section] : undefined;
  if (!page) notFound();
  return <main className="main shell">
    <article className="doc"><p><Link href="/">Back to Downloader</Link></p><h1>{page.title}</h1>{page.text}</article>
  </main>;
}

const AWS_SERVICES = [
  "Amazon S3",
  "Amazon Transcribe",
  "Amazon Bedrock (Strands Agents)",
  "AWS Lambda",
  "API Gateway",
  "EventBridge",
  "Amazon DynamoDB",
  "AWS Amplify",
];

export function AwsFooter() {
  return (
    <footer className="border-t border-[var(--border-warm)] bg-[#fff3e2]/80 mt-10">
      <div className="max-w-2xl mx-auto px-4 sm:px-6 py-5 text-center space-y-2.5">
        <div className="inline-flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-[var(--saffron-deep)]">
          <span className="h-2 w-2 rounded-full bg-[var(--saffron)]" />
          Built on AWS · WeMakeDevs x AWS Winter Hacks
        </div>
        <div className="flex flex-wrap justify-center gap-1.5">
          {AWS_SERVICES.map((service) => (
            <span
              key={service}
              className="rounded-full border border-[var(--border-warm)] bg-[var(--cream-soft)] px-2.5 py-1 text-[11px] font-medium text-[var(--ink-muted)]"
            >
              {service}
            </span>
          ))}
        </div>
      </div>
    </footer>
  );
}

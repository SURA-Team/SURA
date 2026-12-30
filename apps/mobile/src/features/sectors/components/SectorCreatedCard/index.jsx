import JobTitleResultCard from "@/features/job-titles/components/JobTitleResultCard";
import SectorSummary from "@/features/sectors/components/SectorSummary";
import { sectorCreatedResult } from "@/features/sectors/sector-dialogs";
import {
  getSectorStatusPresentation,
  getSectorTypeLabel,
} from "@/features/sectors/sector-presentation";

/**
 * Conclusão do cadastro de setor na própria página (SET 06.25), com o mesmo
 * cartão do cadastro de cargo e a caixa com o tipo e a situação.
 *
 * @param {(sectorId: string) => void} onShowSector
 */
export default function SectorCreatedCard({
  sector,
  onLinkProperties,
  onShowSector,
  onCreateAnother,
}) {
  const result = sectorCreatedResult(sector.name, {
    onLinkProperties,
    onShowSector: () => onShowSector(sector.id),
    onCreateAnother,
  });

  return (
    <JobTitleResultCard outlineWidth={1.5} result={result}>
      <SectorSummary
        rows={[
          ["Tipo do setor", getSectorTypeLabel(sector.type)],
          ["Situação", getSectorStatusPresentation(sector.status).label],
        ]}
      />
    </JobTitleResultCard>
  );
}

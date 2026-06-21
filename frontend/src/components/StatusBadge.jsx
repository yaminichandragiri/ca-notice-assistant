export default function StatusBadge({ status }) {
  const getBadgeClass = () => {
    switch (status) {
      case 'uploaded': return 'badge--uploaded';
      case 'analysed': return 'badge--analysed';
      case 'drafted': return 'badge--drafted';
      case 'reviewed': return 'badge--reviewed';
      case 'approved': return 'badge--approved';
      default: return '';
    }
  };

  const getLabel = () => {
    switch (status) {
      case 'uploaded': return 'New';
      case 'analysed': return 'Analysed';
      case 'drafted': return 'Drafted';
      case 'reviewed': return 'Reviewed';
      case 'approved': return 'Approved';
      default: return status;
    }
  };

  return (
    <span className={`badge ${getBadgeClass()}`}>
      {getLabel()}
    </span>
  );
}

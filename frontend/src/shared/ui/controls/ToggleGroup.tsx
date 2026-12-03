import * as ToggleGroupPrimitive from '@radix-ui/react-toggle-group';

type ToggleGroupProps = Omit<ToggleGroupPrimitive.ToggleGroupSingleProps, 'type' | 'aria-label'> & {
  ariaLabel: string;
};

function Root({ ariaLabel, ...props }: ToggleGroupProps) {
  return <ToggleGroupPrimitive.Root {...props} type="single" aria-label={ariaLabel} />;
}

export const ToggleGroup = {
  Root,
  Item: ToggleGroupPrimitive.Item,
};
